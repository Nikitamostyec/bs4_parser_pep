from pathlib import Path

MAIN_DOC_URL = 'https://docs.python.org/3/'
BASE_DIR = Path(__file__).parent.parent
DOWNLOADS_URL = 'https://docs.python.org/3/download.html'
WHATS_NEW_URL = 'https://docs.python.org/3/whatsnew/'

PEP_URL = 'https://peps.python.org/'

EXPECTED_STATUS = {
    'A': 'Active',
    'D': 'Deferred',
    'F': 'Final',
    'P': 'Provisional',
    'R': 'Rejected',
    'S': 'Superseded',
    'W': 'Withdrawn',
}

OUTPUT_PRETTY = 'pretty'
OUTPUT_FILE = 'file'
OUTPUT_CHOICES = [OUTPUT_PRETTY, OUTPUT_FILE]
DOWNLOADS_DIR_NAME = 'downloads'
RESULTS_DIR_NAME = 'results'
