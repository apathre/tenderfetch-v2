"""Diagnostic: is each NIC portal reachable from this runner? Plain GETs of
the public home page; no captcha page is touched."""
import subprocess, sys
print("runner ip country:", subprocess.run("curl -s -m 15 https://ipinfo.io/country", shell=True, capture_output=True, text=True).stdout.strip())
for h in sys.argv[2:]:
    for path in ("/", "/nggepnic/", "/nicgep/app"):
        r = subprocess.run(["curl", "-sS", "-m", "40", "-o", "/dev/null", "-L", "-w",
                            "%{http_code} ip=%{remote_ip} connect=%{time_connect} tls=%{time_appconnect} total=%{time_total} size=%{size_download}",
                            f"https://{h}{path}"], capture_output=True, text=True)
        print("REACH", h, path, r.stdout, r.stderr.strip()[:150], flush=True)
