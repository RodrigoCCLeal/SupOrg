"""Sobe o Organizador e abre no navegador (usado por "Abrir Organizador.bat").

Se o app já estiver rodando, só abre o navegador. Use `--sem-navegador`
para subir sem abrir o navegador.
"""
import socket
import sys
import threading
import webbrowser

from app import create_app

HOST = "127.0.0.1"
PORTA = 5000
URL = f"http://{HOST}:{PORTA}/"


def ja_esta_rodando():
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex((HOST, PORTA)) == 0


def main(argv):
    abrir_navegador = "--sem-navegador" not in argv
    if ja_esta_rodando():
        print(f"O Organizador já está aberto em {URL}")
        if abrir_navegador:
            webbrowser.open(URL)
        return
    if abrir_navegador:
        threading.Timer(1.0, webbrowser.open, args=(URL,)).start()
    print(f"Organizador rodando em {URL}")
    print("Para encerrar, feche esta janela.")
    create_app().run(host=HOST, port=PORTA, debug=False)


if __name__ == "__main__":
    main(sys.argv[1:])
