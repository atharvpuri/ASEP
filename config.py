"""
OPERATION NETGUARD - Configuration Module
Centralized configuration for color palette, UI constants, and file paths.
Adheres to brutalist design system with military-grade enterprise aesthetics.
"""

import os
from pathlib import Path

# ============================================================================
# APPLICATION METADATA
# ============================================================================
APP_NAME = "OPERATION NETGUARD"
APP_VERSION = "1.0.0"
APP_TITLE = f"{APP_NAME} v{APP_VERSION} - Network Intrusion Monitor"

# ============================================================================
# DIRECTORY STRUCTURE
# ============================================================================
BASE_DIR = Path(__file__).parent.absolute()
DATA_DIR = BASE_DIR / "data"
DB_DIR = DATA_DIR / "databases"
LOG_DIR = BASE_DIR / "logs"

# Ensure directories exist
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_DIR.mkdir(parents=True, exist_ok=True)
LOG_DIR.mkdir(parents=True, exist_ok=True)

# ============================================================================
# DATABASE & FILE PATHS
# ============================================================================
THREAT_DATABASE_PATH = DB_DIR / "threats.txt"
GEOIP_DATABASE_PATH = DB_DIR / "GeoLite2-City.mmdb"
APPLICATION_LOG_PATH = LOG_DIR / "netguard.log"
CONNECTION_LOG_PATH = LOG_DIR / "connections.log"

# ============================================================================
# COLOR PALETTE (HEX) - BRUTALIST DESIGN SYSTEM
# ============================================================================
COLOR_APP_BACKGROUND = "#0A0A0A"          # Deepest grey/black
COLOR_PANEL_BACKGROUND = "#121212"        # Panel/card background
COLOR_BORDER_DIVIDER = "#2A2A2A"          # Borders and dividers
COLOR_TEXT_PRIMARY = "#E0E0E0"            # Standard text
COLOR_TEXT_SECONDARY = "#757575"          # Muted/secondary text
COLOR_TEXT_SAFE = "#FFFFFF"               # Safe/system text (white)
COLOR_ALERT_MALICIOUS = "#D32F2F"         # Crimson red for threats
COLOR_HIGHLIGHT_BLOCKED = "#330000"       # Dark red for blocked rows

# ============================================================================
# TYPOGRAPHY
# ============================================================================
FONT_FAMILY_MONOSPACE = "Consolas"  # Primary monospace font
FONT_FAMILY_FALLBACK = "Courier New"  # Fallback monospace font
FONT_SIZE_HEADER = 14
FONT_SIZE_TABLE = 10
FONT_SIZE_LOG = 9

# Font weight constants (QFont.Weight)
FONT_WEIGHT_NORMAL = 400
FONT_WEIGHT_BOLD = 700

# ============================================================================
# UI LAYOUT CONSTANTS
# ============================================================================
BORDER_WIDTH = 2  # px - Sharp brutalist borders
CORNER_RADIUS = 0  # px - No curves, only 90-degree angles
PADDING_STANDARD = 8  # px
PADDING_LARGE = 16  # px
PANEL_SPACING = 2  # px - Space between panels

# ============================================================================
# WINDOW GEOMETRY
# ============================================================================
WINDOW_WIDTH = 1600
WINDOW_HEIGHT = 1000
WINDOW_MIN_WIDTH = 1200
WINDOW_MIN_HEIGHT = 800

# ============================================================================
# TABLE WIDGET SETTINGS
# ============================================================================
APP_TRACKER_COLUMNS = ["APP NAME", "PID", "LOCAL PORT", "REMOTE IP", "STATUS"]
APP_TRACKER_UPDATE_INTERVAL = 1000  # milliseconds
APP_TRACKER_ROW_HEIGHT = 22  # pixels

# ============================================================================
# NETWORK MONITORING SETTINGS
# ============================================================================
PACKET_SNIFFER_INTERFACE = "0.0.0.0"  # Sniff on all interfaces
PACKET_FILTER_EXPRESSION = "ip"  # Only IPv4 packets
PROCESS_MAPPER_INTERVAL = 1000  # milliseconds - Update every 1 second
CONNECTION_MAP_UPDATE_INTERVAL = 2000  # milliseconds

# ============================================================================
# THREAT DETECTION SETTINGS
# ============================================================================
ALERT_COOLDOWN_PERIOD = 3600  # seconds (1 hour) - Prevent alert spam
MAX_THREAT_LOG_LINES = 10000  # Maximum lines to keep in threat log

# ============================================================================
# THREAT DATABASE SETTINGS
# ============================================================================
THREAT_DATABASE_CHUNK_SIZE = 100000  # Lines to read per batch
THREAT_LOOKUP_TIMEOUT = 0.01  # seconds - Max lookup time

# ============================================================================
# GEOLOCATION & MAP SETTINGS
# ============================================================================
GEOIP_LOOKUP_TIMEOUT = 0.05  # seconds - GeoIP lookup timeout
WORLD_MAP_WIDTH = 800  # pixels
WORLD_MAP_HEIGHT = 500  # pixels
MAP_DOT_SIZE = 2  # pixels
MAP_DOT_COLOR_NORMAL = COLOR_TEXT_SECONDARY  # #757575
MAP_DOT_COLOR_BLOCKED = COLOR_ALERT_MALICIOUS  # #D32F2F

# ============================================================================
# LOGGING & DEBUG
# ============================================================================
ENABLE_DEBUG_LOGGING = True
LOG_LEVEL = "INFO"  # DEBUG, INFO, WARNING, ERROR, CRITICAL
LOG_MAX_SIZE = 50 * 1024 * 1024  # 50 MB per log file
LOG_BACKUP_COUNT = 5  # Keep 5 rotated log files

# ============================================================================
# PERFORMANCE & THREADING
# ============================================================================
THREAD_POOL_SIZE = 4
SNIFFER_TIMEOUT_SECONDS = 1.0  # Packet capture timeout
QUEUE_MAX_SIZE = 5000  # Maximum queued packets/events

# ============================================================================
# STYLESHEET (Global PyQt6 CSS)
# ============================================================================
GLOBAL_STYLESHEET = f"""
    QMainWindow {{
        background-color: {COLOR_APP_BACKGROUND};
        color: {COLOR_TEXT_PRIMARY};
        border: none;
    }}
    
    QWidget {{
        background-color: {COLOR_APP_BACKGROUND};
        color: {COLOR_TEXT_PRIMARY};
    }}
    
    QTableWidget {{
        background-color: {COLOR_PANEL_BACKGROUND};
        color: {COLOR_TEXT_PRIMARY};
        gridline-color: {COLOR_BORDER_DIVIDER};
        border: {BORDER_WIDTH}px solid {COLOR_BORDER_DIVIDER};
    }}
    
    QHeaderView::section {{
        background-color: {COLOR_PANEL_BACKGROUND};
        color: {COLOR_TEXT_SAFE};
        padding: 4px;
        border: {BORDER_WIDTH}px solid {COLOR_BORDER_DIVIDER};
        font-weight: bold;
    }}
    
    QTableWidget::item {{
        padding: 2px;
        border-bottom: 1px solid {COLOR_BORDER_DIVIDER};
    }}
    
    QTextEdit {{
        background-color: {COLOR_PANEL_BACKGROUND};
        color: {COLOR_TEXT_PRIMARY};
        border: {BORDER_WIDTH}px solid {COLOR_BORDER_DIVIDER};
        font-family: {FONT_FAMILY_MONOSPACE};
        font-size: {FONT_SIZE_LOG}pt;
    }}
    
    QLabel {{
        color: {COLOR_TEXT_PRIMARY};
    }}
    
    QFrame {{
        border: {BORDER_WIDTH}px solid {COLOR_BORDER_DIVIDER};
        background-color: {COLOR_PANEL_BACKGROUND};
    }}
    
    QPushButton {{
        background-color: {COLOR_PANEL_BACKGROUND};
        color: {COLOR_TEXT_PRIMARY};
        border: {BORDER_WIDTH}px solid {COLOR_BORDER_DIVIDER};
        padding: 6px;
    }}
    
    QPushButton:hover {{
        background-color: {COLOR_BORDER_DIVIDER};
    }}
    
    QPushButton:pressed {{
        background-color: {COLOR_BORDER_DIVIDER};
    }}
    
    QScrollBar:vertical {{
        background-color: {COLOR_PANEL_BACKGROUND};
        border: {BORDER_WIDTH}px solid {COLOR_BORDER_DIVIDER};
        width: 16px;
    }}
    
    QScrollBar::handle:vertical {{
        background-color: {COLOR_BORDER_DIVIDER};
        border-radius: 0px;
        min-height: 20px;
    }}
    
    QScrollBar:horizontal {{
        background-color: {COLOR_PANEL_BACKGROUND};
        border: {BORDER_WIDTH}px solid {COLOR_BORDER_DIVIDER};
        height: 16px;
    }}
    
    QScrollBar::handle:horizontal {{
        background-color: {COLOR_BORDER_DIVIDER};
        border-radius: 0px;
        min-width: 20px;
    }}
"""

# ============================================================================
# UTILITY FUNCTION: CSS COLOR CONVERSIONS
# ============================================================================
def hex_to_rgb(hex_color: str) -> tuple:
    """
    Convert a hex color code to an RGB tuple.
    
    Args:
        hex_color: String in format "#RRGGBB"
        
    Returns:
        Tuple of (R, G, B) integers in range 0-255
    """
    hex_color = hex_color.lstrip("#")
    return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))


def rgb_to_hex(r: int, g: int, b: int) -> str:
    """
    Convert RGB tuple to hex color code.
    
    Args:
        r: Red component (0-255)
        g: Green component (0-255)
        b: Blue component (0-255)
        
    Returns:
        String in format "#RRGGBB"
    """
    return f"#{r:02x}{g:02x}{b:02x}"
