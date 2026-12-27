"""Allow ``python -m vneinvoice``."""

import sys

from .cli import main

sys.exit(main())
