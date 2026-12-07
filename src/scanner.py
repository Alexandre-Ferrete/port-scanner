import socket
def scanner(ip, port, ifBanner, timeout):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        try:
            sock.settimeout(timeout)
            sock.connect((ip, port))
            if not ifBanner:
                return (None, False, "NO-BANNER")
            data = sock.recv(1024)
            return (data if data else None, True, "ABERTO")
        except ConnectionRefusedError:
            return (None, False, "FECHADO")
        except TimeoutError:
            return (None, False, "TIMEOUT")
        except OSError:
            return (None, False, "ERROR")
