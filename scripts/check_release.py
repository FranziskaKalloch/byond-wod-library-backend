import json
import sys
import time
import urllib.request

revision = sys.argv[1]
for attempt in range(12):
    try:
        request = urllib.request.Request('https://byond-workout.franziska-kalloch.de/api/session', headers={'Cache-Control':'no-cache'})
        with urllib.request.urlopen(request, timeout=15) as response:
            payload = json.load(response)
            if response.headers.get('X-BYOND-Revision') == revision and 'csrfToken' in payload:
                print('New backend release is serving requests.')
                break
    except Exception:
        pass
    if attempt == 11:
        raise SystemExit('New backend release did not become healthy. Check the private startup-error.log; the persistent database was not replaced.')
    time.sleep(5)
