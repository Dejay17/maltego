import socket
import requests
import ssl
import asyncio
from concurrent.futures import ThreadPoolExecutor

class WraithAutomatedRecon:
    """
    Wraith Network Recon Engine
    Real, non-mocked data acquisition for Domains & IPs.
    Features: DNS records, Port Scanning, SSL info, Server Headers.
    """
    def __init__(self):
        self.common_ports = [21, 22, 23, 25, 53, 80, 110, 143, 443, 445, 3306, 3389, 8080, 8443]

    async def run_scan(self, target: str):
        target = target.replace("http://", "").replace("https://", "").split("/")[0]
        results = []
        
        loop = asyncio.get_event_loop()
        with ThreadPoolExecutor(max_workers=5) as pool:
            ip = await loop.run_in_executor(pool, self._resolve_ip, target)
            if ip:
                results.append({"type": "DNS", "info": f"Resolved {target} to IP: {ip}"})
            else:
                results.append({"type": "DNS", "info": f"Failed to resolve {target}"})
                return results

            # Port Scan
            open_ports = await loop.run_in_executor(pool, self._scan_ports, ip)
            for p in open_ports:
                results.append({"type": "PORT", "info": f"Port {p} is OPEN"})

            # HTTP Headers
            headers = await loop.run_in_executor(pool, self._get_headers, target)
            if headers:
                for k, v in headers.items():
                    results.append({"type": "HTTP", "info": f"{k}: {v}"})

            # SSL Info
            ssl_info = await loop.run_in_executor(pool, self._get_ssl, target)
            if ssl_info:
                results.append({"type": "SSL", "info": f"Issued To: {ssl_info.get('subject')}"})
                results.append({"type": "SSL", "info": f"Issued By: {ssl_info.get('issuer')}"})

        return results

    def _resolve_ip(self, domain):
        try:
            return socket.gethostbyname(domain)
        except:
            return None

    def _scan_ports(self, ip):
        open_ports = []
        for port in self.common_ports:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(0.5)
            result = sock.connect_ex((ip, port))
            if result == 0:
                open_ports.append(port)
            sock.close()
        return open_ports

    def _get_headers(self, domain):
        try:
            resp = requests.get(f"http://{domain}", timeout=3, allow_redirects=False)
            return dict(resp.headers)
        except:
            return {}

    def _get_ssl(self, domain):
        try:
            ctx = ssl.create_default_context()
            with ctx.wrap_socket(socket.socket(), server_hostname=domain) as s:
                s.settimeout(3.0)
                s.connect((domain, 443))
                cert = s.getpeercert()
                subject = dict(x[0] for x in cert['subject']).get('commonName')
                issuer = dict(x[0] for x in cert['issuer']).get('organizationName')
                return {"subject": subject, "issuer": issuer}
        except:
            return None
