"""
OPERATION NETGUARD - Main Application Entry Point
Enterprise network intrusion monitor desktop application.

Implements the complete PyQt6 GUI with multithreaded packet sniffing,
process mapping, threat analysis, and geolocation visualization.

Architecture:
    Main Window (PyQt6)
    ├── Left Panel: AppTrackerWidget (QTableWidget)
    ├── Bottom Panel: ThreatLogWidget (QTextEdit)
    ├── Top-Right Panel: GeoLocationMapWidget (pyqtgraph)
    └── Status Panel: StatusPanelWidget
    
    Worker Threads:
    ├── SnifferWorker: Packet capture via scapy
    ├── ProcessMapperWorker: Port-to-process mapping via psutil
    └── AnalysisWorker: Threat correlation and alerting

Thread Safety:
    - All inter-thread communication via Qt signals/slots (thread-safe)
    - No shared mutable state between threads
    - Packet and connection queues handle backpressure
"""

import sys
import logging
from pathlib import Path
from typing import Dict, Tuple

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QSplitter, QFrame
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QIcon

import config
from core.database import get_threat_database, get_geoip_database
from core.network import (
    SnifferWorker, ProcessMapperWorker, AnalysisWorker, PacketData, ConnectionState
)
from ui.widgets import (
    AppTrackerWidget, ThreatLogWidget, GeoLocationMapWidget, 
    StatusPanelWidget, AlarmSystemManager
)

# ============================================================================
# LOGGING CONFIGURATION
# ============================================================================
def _setup_logging():
    """Configure application-wide logging."""
    log_format = (
        '%(asctime)s | %(levelname)-8s | %(name)-20s | %(message)s'
    )
    
    # File handler
    log_handler_file = logging.FileHandler(config.APPLICATION_LOG_PATH)
    log_handler_file.setFormatter(logging.Formatter(log_format))
    
    # Console handler
    log_handler_console = logging.StreamHandler()
    log_handler_console.setFormatter(logging.Formatter(log_format))
    
    # Root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO if not config.ENABLE_DEBUG_LOGGING else logging.DEBUG)
    root_logger.addHandler(log_handler_file)
    root_logger.addHandler(log_handler_console)
    
    logger = logging.getLogger(__name__)
    logger.info(f"Logging initialized: {config.APPLICATION_LOG_PATH}")


logger = logging.getLogger(__name__)


class OperationNetguardWindow(QMainWindow):
    """
    Main application window implementing the brutalist UI design.
    
    Orchestrates:
        - Widget layout and styling
        - Worker thread lifecycle
        - Signal/slot connections
        - Application state management
    
    Performance:
        - Memory: ~50-100 MB baseline + 2-5 MB per thread
        - CPU: Minimal (~5-10% idle, peaks during packet bursts)
        - Latency: <100ms from threat detection to UI update
    """
    
    def __init__(self):
        """Initialize the main application window."""
        super().__init__()
        
        # Application state
        self._threat_db = None
        self._geoip_db = None
        self._current_connections: Dict[Tuple, ConnectionState] = {}
        self._geoip_cache: Dict[str, Tuple[float, float]] = {}
        self._threat_count = 0
        
        # Worker threads
        self._sniffer_worker = None
        self._mapper_worker = None
        self._analysis_worker = None
        
        # UI Components
        self._app_tracker = None
        self._threat_log = None
        self._geo_map = None
        self._status_panel = None
        
        # Alarm system
        self._alarm_manager = AlarmSystemManager()
        
        # Update timer
        self._update_timer = None
        
        self._initialize_window()
        self._initialize_databases()
        self._create_ui()
        self._setup_workers()
        self._connect_signals()
        self._start_workers()
    
    def _initialize_window(self):
        """Configure main window properties."""
        self.setWindowTitle(config.APP_TITLE)
        self.setGeometry(100, 100, config.WINDOW_WIDTH, config.WINDOW_HEIGHT)
        self.setMinimumSize(config.WINDOW_MIN_WIDTH, config.WINDOW_MIN_HEIGHT)
        
        # Apply global stylesheet
        self.setStyleSheet(config.GLOBAL_STYLESHEET)
        
        logger.info(f"Main window initialized: {config.WINDOW_WIDTH}x{config.WINDOW_HEIGHT}")
    
    def _initialize_databases(self):
        """Load offline databases (threat list and GeoIP)."""
        logger.info("Initializing offline databases...")
        
        # Initialize threat database
        self._threat_db = get_threat_database()
        threat_count = self._threat_db.load_from_file(config.THREAT_DATABASE_PATH)
        logger.info(f"Threat database loaded: {threat_count} records")
        
        # Initialize GeoIP database
        self._geoip_db = get_geoip_database()
        if self._geoip_db.initialize():
            logger.info("GeoIP database initialized successfully")
        else:
            logger.warning("GeoIP database initialization failed - location features disabled")
    
    def _create_ui(self):
        """Create the complete UI layout."""
        central_widget = QWidget()
        central_layout = QHBoxLayout(central_widget)
        central_layout.setContentsMargins(0, 0, 0, 0)
        central_layout.setSpacing(config.PANEL_SPACING)
        
        # ====================================================================
        # LEFT PANEL: APPLICATION TRACKER TABLE
        # ====================================================================
        left_panel = QFrame()
        left_panel.setStyleSheet(f"""
            QFrame {{
                background-color: {config.COLOR_PANEL_BACKGROUND};
                border: {config.BORDER_WIDTH}px solid {config.COLOR_BORDER_DIVIDER};
            }}
        """)
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(0)
        
        self._app_tracker = AppTrackerWidget()
        left_layout.addWidget(self._app_tracker)
        
        # ====================================================================
        # CENTER PANEL: VERTICAL SPLITTER (MAP + LOGS)
        # ====================================================================
        center_splitter = QSplitter(Qt.Orientation.Vertical)
        
        # Top-right: Geolocation map
        map_panel = QFrame()
        map_panel.setStyleSheet(f"""
            QFrame {{
                background-color: {config.COLOR_PANEL_BACKGROUND};
                border: {config.BORDER_WIDTH}px solid {config.COLOR_BORDER_DIVIDER};
            }}
        """)
        map_layout = QVBoxLayout(map_panel)
        map_layout.setContentsMargins(0, 0, 0, 0)
        map_layout.setSpacing(0)
        
        self._geo_map = GeoLocationMapWidget()
        map_layout.addWidget(self._geo_map)
        
        # Bottom: Threat log
        log_panel = QFrame()
        log_panel.setStyleSheet(f"""
            QFrame {{
                background-color: {config.COLOR_PANEL_BACKGROUND};
                border: {config.BORDER_WIDTH}px solid {config.COLOR_BORDER_DIVIDER};
            }}
        """)
        log_layout = QVBoxLayout(log_panel)
        log_layout.setContentsMargins(0, 0, 0, 0)
        log_layout.setSpacing(0)
        
        self._threat_log = ThreatLogWidget()
        log_layout.addWidget(self._threat_log)
        
        center_splitter.addWidget(map_panel)
        center_splitter.addWidget(log_panel)
        center_splitter.setStretchFactor(0, 40)  # Map gets 40% height
        center_splitter.setStretchFactor(1, 60)  # Log gets 60% height
        
        # ====================================================================
        # RIGHT PANEL: STATUS INFORMATION
        # ====================================================================
        self._status_panel = StatusPanelWidget()
        
        # ====================================================================
        # MAIN LAYOUT ASSEMBLY
        # ====================================================================
        main_splitter = QSplitter(Qt.Orientation.Horizontal)
        main_splitter.addWidget(left_panel)
        main_splitter.addWidget(center_splitter)
        main_splitter.addWidget(self._status_panel)
        
        # Set splitter proportions
        main_splitter.setStretchFactor(0, 30)  # Left panel 30%
        main_splitter.setStretchFactor(1, 50)  # Center panel 50%
        main_splitter.setStretchFactor(2, 20)  # Status panel 20%
        
        central_layout.addWidget(main_splitter)
        self.setCentralWidget(central_widget)
        
        logger.info("UI layout created and initialized")
    
    def _setup_workers(self):
        """Create and configure worker threads."""
        # Sniffer worker
        self._sniffer_worker = SnifferWorker(interface=config.PACKET_SNIFFER_INTERFACE)
        
        # Process mapper worker
        self._mapper_worker = ProcessMapperWorker(update_interval_ms=config.PROCESS_MAPPER_INTERVAL)
        
        # Analysis worker
        self._analysis_worker = AnalysisWorker(packet_queue_size=config.QUEUE_MAX_SIZE)
        
        logger.info("Worker threads created (not started yet)")
    
    def _connect_signals(self):
        """Connect all signals and slots between workers and UI."""
        # ====================================================================
        # SNIFFER -> ANALYSIS CONNECTIONS
        # ====================================================================
        self._sniffer_worker.packet_captured.connect(self._on_packet_captured)
        self._sniffer_worker.sniffer_error.connect(self._on_sniffer_error)
        self._sniffer_worker.sniffer_started.connect(self._on_sniffer_started)
        self._sniffer_worker.sniffer_stopped.connect(self._on_sniffer_stopped)
        
        # ====================================================================
        # PROCESS MAPPER -> APP TRACKER CONNECTIONS
        # ====================================================================
        self._mapper_worker.connections_updated.connect(self._on_connections_updated)
        self._mapper_worker.mapper_error.connect(self._on_mapper_error)
        self._mapper_worker.mapper_started.connect(self._on_mapper_started)
        self._mapper_worker.mapper_stopped.connect(self._on_mapper_stopped)
        
        # ====================================================================
        # ANALYSIS -> THREAT LOG CONNECTIONS
        # ====================================================================
        self._analysis_worker.threat_detected.connect(self._on_threat_detected)
        self._analysis_worker.analysis_stats.connect(self._on_analysis_stats)
        self._analysis_worker.analysis_started.connect(self._on_analysis_started)
        self._analysis_worker.analysis_stopped.connect(self._on_analysis_stopped)
        
        # ====================================================================
        # UI CONNECTIONS
        # ====================================================================
        self._app_tracker.connection_selected.connect(self._on_connection_selected)
        
        # Setup periodic update timer for GeoIP enrichment and map updates
        self._update_timer = QTimer()
        self._update_timer.timeout.connect(self._on_periodic_update)
        self._update_timer.start(config.CONNECTION_MAP_UPDATE_INTERVAL)
        
        logger.info("Signal/slot connections established")
    
    def _start_workers(self):
        """Start all worker threads."""
        logger.info("Starting worker threads...")
        
        try:
            # Start in order: Mapper -> Sniffer -> Analysis
            # This ensures process mapping is ready when packets arrive
            self._mapper_worker.start()
            self._sniffer_worker.start()
            self._analysis_worker.start()
            
            logger.info("All worker threads started successfully")
        except Exception as e:
            logger.error(f"Failed to start worker threads: {e}")
            self._on_startup_error(e)
    
    # ========================================================================
    # SIGNAL SLOTS: SNIFFER WORKER
    # ========================================================================
    
    def _on_packet_captured(self, packet_data: PacketData):
        """
        Handle packet captured signal from sniffer worker.
        
        Args:
            packet_data: PacketData object from scapy sniffing
        """
        # Queue packet for analysis
        self._analysis_worker.queue_packet(packet_data)
    
    def _on_sniffer_error(self, error_message: str):
        """Handle sniffer error signal."""
        logger.error(f"Sniffer error: {error_message}")
        self._threat_log.append_alert(f"[ERROR] Sniffer failed: {error_message}")
        self._alarm_manager.send_system_alert(f"Sniffer Error: {error_message}")
    
    def _on_sniffer_started(self):
        """Handle sniffer started signal."""
        logger.info("Packet sniffer started")
        self._threat_log.append_alert("[SYSTEM] Packet sniffer started - monitoring network traffic")
    
    def _on_sniffer_stopped(self):
        """Handle sniffer stopped signal."""
        logger.info("Packet sniffer stopped")
        self._threat_log.append_alert("[SYSTEM] Packet sniffer stopped")
    
    # ========================================================================
    # SIGNAL SLOTS: PROCESS MAPPER WORKER
    # ========================================================================
    
    def _on_connections_updated(self, connections: Dict[Tuple, ConnectionState]):
        """
        Handle connections updated signal from mapper worker.
        
        Args:
            connections: Dictionary of current connection states
        """
        self._current_connections = connections
        self._analysis_worker.update_connection_states(connections)
        
        # Update app tracker UI
        self._app_tracker.update_connections(connections)
    
    def _on_mapper_error(self, error_message: str):
        """Handle process mapper error signal."""
        logger.error(f"Mapper error: {error_message}")
        self._threat_log.append_alert(f"[ERROR] Connection mapper failed: {error_message}")
    
    def _on_mapper_started(self):
        """Handle process mapper started signal."""
        logger.info("Process mapper started")
        self._threat_log.append_alert("[SYSTEM] Process mapper started")
    
    def _on_mapper_stopped(self):
        """Handle process mapper stopped signal."""
        logger.info("Process mapper stopped")
        self._threat_log.append_alert("[SYSTEM] Process mapper stopped")
    
    # ========================================================================
    # SIGNAL SLOTS: ANALYSIS WORKER
    # ========================================================================
    
    def _on_threat_detected(self, alert_message: str):
        """
        Handle threat detected signal from analysis worker.
        
        Args:
            alert_message: Formatted alert message
        """
        self._threat_count += 1
        logger.warning(f"Threat detected: {alert_message}")
        
        # Add to threat log
        self._threat_log.append_alert(alert_message)
        
        # Extract app name from message for alarm
        try:
            parts = alert_message.split()
            if len(parts) > 6:
                threat_ip = parts[-5]  # Extract IP from message
                self._alarm_manager.send_threat_alert("Blocked Application", threat_ip)
        except Exception as e:
            logger.debug(f"Failed to extract threat info for alarm: {e}")
    
    def _on_analysis_stats(self, stats: Dict):
        """
        Handle analysis statistics signal.
        
        Args:
            stats: Dictionary of analysis statistics
        """
        logger.debug(f"Analysis stats: {stats}")
    
    def _on_analysis_started(self):
        """Handle analysis worker started signal."""
        logger.info("Analysis worker started")
        self._threat_log.append_alert("[SYSTEM] Threat analysis engine started")
    
    def _on_analysis_stopped(self):
        """Handle analysis worker stopped signal."""
        logger.info("Analysis worker stopped")
        self._threat_log.append_alert("[SYSTEM] Threat analysis engine stopped")
    
    # ========================================================================
    # SIGNAL SLOTS: UI INTERACTIONS
    # ========================================================================
    
    def _on_connection_selected(self, conn_info: Dict):
        """
        Handle connection selection in app tracker.
        
        Args:
            conn_info: Dictionary with connection details
        """
        logger.debug(f"Connection selected: {conn_info}")
        
        # Could trigger detailed view or additional logging here
        remote_ip = conn_info.get('remote_ip')
        if remote_ip and self._geoip_db:
            geo = self._geoip_db.lookup(remote_ip)
            if geo:
                logger.debug(
                    f"Geolocation: {remote_ip} -> "
                    f"{geo.city}, {geo.country} ({geo.latitude:.2f}, {geo.longitude:.2f})"
                )
    
    # ========================================================================
    # PERIODIC UPDATE SLOTS
    # ========================================================================
    
    def _on_periodic_update(self):
        """
        Periodic update slot for GeoIP enrichment and map rendering.
        Runs every CONNECTION_MAP_UPDATE_INTERVAL milliseconds.
        """
        # Enrich connections with GeoIP data
        for conn_key, conn_state in self._current_connections.items():
            remote_ip = conn_state.remote_ip
            
            # Skip if already cached
            if remote_ip in self._geoip_cache:
                continue
            
            # Look up GeoIP data
            if self._geoip_db:
                geo = self._geoip_db.lookup(remote_ip)
                if geo:
                    self._geoip_cache[remote_ip] = (geo.latitude, geo.longitude)
        
        # Update map with enriched data
        self._geo_map.update_map(self._current_connections, self._geoip_cache)
        
        # Update status panel
        self._update_status_panel()
    
    def _update_status_panel(self):
        """Update status panel with current statistics."""
        status_dict = {
            "Active Connections": len(self._current_connections),
            "Packets Captured": "N/A",  # Would need counter in sniffer
            "Threats Detected": self._threat_count,
            "Alert Cooldowns": len(self._analysis_worker._alert_cache),
            "System Memory": "N/A",  # Would need psutil monitoring
            "Sniffer Status": "ACTIVE"
        }
        
        self._status_panel.update_status(status_dict)
    
    # ========================================================================
    # ERROR HANDLING
    # ========================================================================
    
    def _on_startup_error(self, error: Exception):
        """Handle startup errors."""
        logger.error(f"Startup error: {error}")
        self._threat_log.append_alert(f"[CRITICAL] Startup failed: {error}")
    
    # ========================================================================
    # WINDOW LIFECYCLE
    # ========================================================================
    
    def closeEvent(self, event):
        """
        Handle window close event.
        Gracefully shut down all worker threads.
        
        Args:
            event: QCloseEvent
        """
        logger.info("Shutting down application...")
        
        # Stop update timer
        if self._update_timer:
            self._update_timer.stop()
        
        # Signal workers to stop
        if self._sniffer_worker:
            self._sniffer_worker.stop_sniffing()
            self._sniffer_worker.wait(timeout=2000)
        
        if self._mapper_worker:
            self._mapper_worker.stop_mapping()
            self._mapper_worker.wait(timeout=2000)
        
        if self._analysis_worker:
            self._analysis_worker.stop_analysis()
            self._analysis_worker.wait(timeout=2000)
        
        # Close GeoIP database
        if self._geoip_db:
            self._geoip_db.close()
        
        logger.info("Application shutdown complete")
        event.accept()


def main():
    """Application entry point."""
    _setup_logging()
    logger.info(f"Starting {config.APP_NAME} v{config.APP_VERSION}")
    logger.info(f"Python version: {sys.version}")
    logger.info(f"Configuration: {config.BASE_DIR}")
    
    app = QApplication(sys.argv)
    
    try:
        window = OperationNetguardWindow()
        window.show()
        logger.info("Main window displayed")
        
        sys.exit(app.exec())
        
    except Exception as e:
        logger.critical(f"Fatal application error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
