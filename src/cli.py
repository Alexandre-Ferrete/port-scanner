import argparse
import socket
import sys
from src.target import target
def parse_portas(raw_ports: str) -> list[int]:
    texto = raw_ports.strip()

    if "-" in texto:
        partes = texto.split("-", maxsplit=1)
        try:
            begin = int(partes[0].strip())
            end = int(partes[1].strip())
        except ValueError as exc:
            raise argparse.ArgumentTypeError(
                f"Intervalo de portas inválido '{raw_ports}': use números inteiros (ex.: 1-1024)."
            ) from exc

        if not (1 <= begin <= 65535 and 1 <= end <= 65535):
            raise argparse.ArgumentTypeError(
                f"Portas fora do intervalo permitido (1-65535): '{raw_ports}'."
            )

        if end < begin:
            raise argparse.ArgumentTypeError(
                f"Intervalo inválido '{raw_ports}': a porta inicial ({begin}) é maior que a final ({end})."
            )

        return list(range(begin, end + 1))

    try:
        porta = int(texto)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            f"Porta inválida '{raw_ports}': tem de ser um número inteiro."
        ) from exc

    if not (1 <= porta <= 65535):
        raise argparse.ArgumentTypeError(
            f"Porta fora do intervalo permitido (1-65535): {porta}."
        )

    return [porta]

def buildParser ()->argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="scanner simples de portas")
    parser.add_argument("target", help="Endereço IP")
    parser.add_argument("-p", help="define que a seguir virão portas", type=parse_portas, default=[1, 1024])
    parser.add_argument("--timeout", type=float ,help="tempo por porta, com casas decimais, em segudos", default=1.0)
    parser.add_argument("-v", help="Mostra todas as portas", action="store_true")    
    parser.add_argument("--banner", type=bool)
    return parser

def run(argv):
    parse = buildParser()
    args = parse.parse_args(argv)
    try:
        if not target(args.target):
            sys.exit(1)
    except ValueError:
        print("ERRo")
    print ("hi")
    print (args)
    
    for p in (args.p):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
                sock.connect((args.target, p))
                sock.settimeout(args.timeout)
                data = sock.recvfrom(8096)
                print(data)
        except ConnectionRefusedError:
            if args.v:
                print(f"[FECHADA] {args.target}: {p}")
        except TimeoutError:
            if args.v:
                print(f"[TIMEOUT]{args.target}: {p} ")
        except OSError as exc:
            if args.v:
                print (f"[ERRO]{args.target}: {p} - {exc}")