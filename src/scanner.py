import socket
def scanner(ip, port, ifBanner, timeout):
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(timeout)
            sock.connect((ip, port))

            if not ifBanner:
                return (None, False)
            try:
                data = sock.recv(8096)
                return (data if data else None, True)
            except TimeoutError or ConnectionRefusedError:
                return (None, True)

    except OSError:
        print("OS error in scanner")
        return (None, False)