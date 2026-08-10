"""Punto de entrada del juego (raiz del proyecto).

Este archivo existe en la raiz a proposito: pygbag empaqueta en el sistema de
archivos virtual (VFS) la carpeta que CONTIENE el main.py que se le pasa.
Teniendolo aca, `pygbag .` incluye tanto `src/` como `assets/`.

Escritorio:  python main.py
Web (dev):   pygbag .
Web (build): pygbag --build .
"""
import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.main import bucle_principal

# pygbag requiere que el modulo principal termine con asyncio.run(...) a nivel
# de modulo, no dentro de un `if __name__ == '__main__'`.
asyncio.run(bucle_principal())
