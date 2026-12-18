"""Start BYOND on Netcup Passenger with vendored Python packages."""
import os
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(ROOT / "vendor")]
os.chdir(ROOT)
os.environ["DJANGO_SETTINGS_MODULE"] = "core.netcup_settings"

try:
    from django.core.wsgi import get_wsgi_application

    application = get_wsgi_application()
    from core.release import prepare_release

    prepare_release(ROOT)
except Exception:
    with (ROOT / "startup-error.log").open("a", encoding="utf-8") as log:
        traceback.print_exc(file=log)
    raise
