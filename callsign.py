# callsign.py
import re
from typing import Dict, List, Tuple, Optional
import random

# Enhanced regex patterns
CALLSIGN_REGEX = re.compile(
    r'\b(?:CQ\s+|DE\s+|QRZ\?\s+)?([A-Z]{1,2}\d[A-Z]{1,3})\b'
)

PREFIX_REGEX = re.compile(
    r'^([A-Z]{1,2}\d?[A-Z]?)'
)

# Comprehensive prefix database (simplified version - expand as needed)
PREFIX_TO_COUNTRY: Dict[str, str] = {
    # A Series
    'A': 'United States', 'AA': 'United States', 'AB': 'United States',
    'AM': 'Spain', 'AN': 'Spain', 'AO': 'Spain',
    'AP': 'Pakistan', 'AQ': 'Pakistan', 'AR': 'Pakistan', 'AS': 'Pakistan',
    'AT': 'India', 'AU': 'India', 'AV': 'India', 'AW': 'India',
    'AX': 'Australia',
    'AY': 'Argentina', 'AZ': 'Argentina',
    'A2': 'Botswana', 'A3': 'Tonga', 'A4': 'Oman', 'A5': 'Bhutan',
    'A6': 'UAE', 'A7': 'Qatar', 'A8': 'Liberia', 'A9': 'Bahrain',
    
    # B Series
    'B': 'China',
    
    # C Series
    'C': 'Canada',
    'CA': 'Chile', 'CB': 'Chile', 'CC': 'Chile', 'CD': 'Chile', 'CE': 'Chile',
    'CF': 'Canada', 'CG': 'Canada', 'CH': 'Canada', 'CI': 'Canada', 'CJ': 'Canada', 'CK': 'Canada',
    'CL': 'Cuba', 'CM': 'Cuba',
    'CN': 'Morocco',
    'CO': 'Cuba',
    'CP': 'Bolivia',
    'CQ': 'Portugal', 'CR': 'Portugal', 'CS': 'Portugal', 'CT': 'Portugal', 'CU': 'Portugal',
    'CV': 'Uruguay', 'CW': 'Uruguay', 'CX': 'Uruguay',
    'CY': 'Canada', 'CZ': 'Canada',
    'C2': 'Nauru', 'C3': 'Andorra', 'C4': 'Cyprus', 'C5': 'Gambia',
    'C6': 'Bahamas', 'C7': 'WMO', 'C8': 'Mozambique', 'C9': 'Mozambique',
    
    # D Series
    'D': 'Germany',
    'DL': 'Germany', 'DM': 'Germany', 'DN': 'Germany', 'DO': 'Germany',
    'DS': 'South Korea', 'DT': 'South Korea',
    'DU': 'Philippines',
    
    # Common prefixes
    'VK': 'Australia', 'ZL': 'New Zealand', 'ZS': 'South Africa',
    'K': 'United States', 'N': 'United States', 'W': 'United States',
    'JA': 'Japan', 'JH': 'Japan', 'JI': 'Japan', 'JJ': 'Japan', 'JK': 'Japan',
    'F': 'France', 'G': 'United Kingdom', 'I': 'Italy',
    'UA': 'Russia', 'UB': 'Russia', 'UC': 'Russia', 'UD': 'Russia', 'UE': 'Russia',
    'OH': 'Finland', 'OJ': 'Finland',
    'OE': 'Austria',
    'PA': 'Netherlands', 'PB': 'Netherlands', 'PC': 'Netherlands', 'PD': 'Netherlands',
    'ON': 'Belgium', 'OO': 'Belgium', 'OP': 'Belgium', 'OQ': 'Belgium', 'OR': 'Belgium',
    'SM': 'Sweden', 'SN': 'Sweden', 'SO': 'Sweden', 'SP': 'Sweden',
    'LA': 'Norway', 'LB': 'Norway', 'LC': 'Norway', 'LD': 'Norway',
    'HA': 'Hungary', 'HB': 'Switzerland', 'HC': 'Ecuador', 'HE': 'Switzerland',
    'EI': 'Ireland', 'EJ': 'Ireland',
    'ES': 'Estonia',
    'LY': 'Lithuania', 'LZ': 'Bulgaria',
    'PY': 'Brazil', 'PP': 'Brazil', 'PQ': 'Brazil',
    'LU': 'Argentina', 'LW': 'Argentina',
    'CE': 'Chile', 'CA': 'Chile',
    'CX': 'Uruguay',
    'OA': 'Peru', 'OB': 'Peru',
    'YY': 'Venezuela',
    'HK': 'Colombia', 'HJ': 'Colombia',
    'HR': 'Honduras',
    'TG': 'Guatemala',
    'TI': 'Costa Rica',
    'TA': 'Turkey',
    'UR': 'Ukraine',
    'YO': 'Romania',
    'YU': 'Serbia',
    'Z3': 'North Macedonia',
    'S5': 'Slovenia',
    '9A': 'Croatia',
    'T7': 'San Marino',
    '4O': 'Montenegro',
    'Z6': 'Kosovo'
}

def extract_callsigns(text: str) -> List[str]:
    """Extract all valid callsigns from text."""
    if not text:
        return []
    
    text = text.upper()
    # Remove common CW words to clean up text
    text = re.sub(r'\b(?:CQ|DE|QRZ?|BK|KN|AR|SK)\b', ' ', text)
    
    callsigns = CALLSIGN_REGEX.findall(text)
    return list(set(callsigns))

def get_prefix_from_callsign(callsign: str) -> Optional[str]:
    """Extract prefix from callsign."""
    if not callsign:
        return None
    
    # Try exact match first
    if callsign in PREFIX_TO_COUNTRY:
        return callsign
    
    # Try with regex
    match = PREFIX_REGEX.match(callsign)
    if match:
        prefix = match.group(1)
        
        # Check exact prefix match
        if prefix in PREFIX_TO_COUNTRY:
            return prefix
        
        # Check first two characters
        if len(prefix) >= 2 and prefix[:2] in PREFIX_TO_COUNTRY:
            return prefix[:2]
        
        # Check first character
        if prefix[0] in PREFIX_TO_COUNTRY:
            return prefix[0]
    
    return None

def get_country_from_prefix(prefix: str) -> str:
    """Get country name from prefix."""
    if not prefix:
        return "Unknown"
    return PREFIX_TO_COUNTRY.get(prefix, "Unknown")

def extract_callsign(text: str) -> dict:
    """
    Extract callsign information from text.
    Returns dictionary with callsign, country, prefix, and confidence.
    """
    if not text:
        return {
            "callsign": None,
            "country": "Unknown",
            "prefix": None,
            "confidence": 0,
            "all_callsigns": []
        }
    
    callsigns = extract_callsigns(text)
    
    if not callsigns:
        return {
            "callsign": None,
            "country": "Unknown",
            "prefix": None,
            "confidence": 0,
            "all_callsigns": []
        }
    
    # Use the first callsign as primary
    primary_callsign = callsigns[0]
    prefix = get_prefix_from_callsign(primary_callsign)
    country = get_country_from_prefix(prefix) if prefix else "Unknown"
    
    # Calculate confidence based on callsign validity
    confidence = min(0.7 + (len(primary_callsign) * 0.05), 0.98)
    
    return {
        "callsign": primary_callsign,
        "country": country,
        "prefix": prefix,
        "confidence": round(confidence, 2),
        "all_callsigns": callsigns
    }

def generate_cw_message(include_callsign=True):
    """Generate a random CW message for testing."""
    templates = [
        "CQ CQ CQ DE {callsign} {callsign} K",
        "{callsign} DE {other_callsign} {other_callsign} R R",
        "CQ TEST CQ TEST DE {callsign} TEST K",
        "QRZ? QRZ? DE {callsign} {callsign} K",
        "CQ DX CQ DX DE {callsign} {callsign} K",
        "{callsign} DE {other_callsign} UR RST 599 599 BK",
        "CQ CONTEST CQ CONTEST DE {callsign} {callsign} K",
        "TEST DE {callsign} {callsign} AR"
    ]
    
    # Random callsigns
    callsigns = ['VK2ABC', 'ZL1XYZ', 'JA1DEF', 'W6GHI', 'G4JKL', 'F5MNO', 'I0PQR']
    
    if include_callsign:
        callsign = random.choice(callsigns)
        other = random.choice([c for c in callsigns if c != callsign])
        template = random.choice(templates)
        return template.format(callsign=callsign, other_callsign=other)
    else:
        return random.choice(["VVV", "TEST", "BK", "AR", "SK"])