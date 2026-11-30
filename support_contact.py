"""Public support contact; organisation account identities remain unchanged."""
import re
SUPPORT_EMAIL = 'tickets@himdubfestival.com'

def public_contact_text(value):
    return re.sub(r'decibelcostume@gmail\.com', SUPPORT_EMAIL, value or '', flags=re.I)
