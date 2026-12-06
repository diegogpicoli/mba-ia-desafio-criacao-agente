"""Comando de subida da API (uv run aurora-api).

Escuta em 127.0.0.1:8000 e, se a máquina tiver IPv6, também em [::1]:8000.
Assim `http://localhost:8000` responde rápido para clientes que tentam IPv6
primeiro (Invoke-RestMethod, urllib), sem esperar o fallback para IPv4.
"""

import socket

import uvicorn

HOST_V4 = "127.0.0.1"
HOST_V6 = "::1"
PORTA = 8000


def _criar_sockets() -> list[socket.socket]:
    sockets: list[socket.socket] = []

    s4 = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s4.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s4.bind((HOST_V4, PORTA))
    sockets.append(s4)

    if socket.has_ipv6:
        try:
            s6 = socket.socket(socket.AF_INET6, socket.SOCK_STREAM)
            try:
                s6.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                s6.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 1)
                s6.bind((HOST_V6, PORTA))
            except OSError:
                s6.close()
                raise
            sockets.append(s6)
        except OSError:
            pass  # IPv6 indisponível: segue só com IPv4

    return sockets


def main() -> None:
    config = uvicorn.Config("aurora.api:app", host=HOST_V4, port=PORTA)
    servidor = uvicorn.Server(config)
    try:
        servidor.run(sockets=_criar_sockets())
    except KeyboardInterrupt:
        # Ctrl+C: o uvicorn já encerrou de forma graciosa e relança o sinal no fim;
        # sem isto o comando termina com um traceback de KeyboardInterrupt.
        pass


if __name__ == "__main__":
    main()
