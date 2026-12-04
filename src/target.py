import ipaddress

def target(arg: str) -> bool:
    allowed_Ips = ["127.0.0.0/8", "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"]
    targetfinal = ipaddress.ip_address(arg)
    for ip in allowed_Ips:
        if targetfinal in ipaddress.ip_network(ip): return True

    return False
    
