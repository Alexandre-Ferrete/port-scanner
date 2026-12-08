import socket
def scanner(ip, port, ifBanner, timeout):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(timeout)
        try:
            sock.connect((ip, port))
        except ConnectionRefusedError as exc:
            return (None, False, "FECHADO", exc)
        except TimeoutError as exc:
            return (None, False, "TIMEOUT", exc)
        except OSError as exc:
            return (None, False, "ERROR", exc)
        if not ifBanner:
            return (None, False, "ABERTO")
        try:
            data = sock.recv(8096)
            return (data if data else None, True, "ABERTO")
        except TimeoutError:
            return (None, True)
        
        except TimeoutError as exc:
            return (None, False, "TIMEOUT", exc)
        except OSError as exc:
            return (None, False, "ERROR", exc)
