import os
import uuid

from PIL import Image, ImageOps, UnidentifiedImageError

from banco import PASTA

PASTA_FOTOS = os.path.join(PASTA, "uploads")
LADO_MAXIMO = 1600          # pixels no lado maior
MAX_FOTOS_POR_ENVIO = 10

Image.MAX_IMAGE_PIXELS =  50_000_000     # recusa imagens gigantescas (protteção)

def salvar_imagem(arquivo_enviado):
    """Valida, reduz e grava a imagem. Devolve o nome do arquivo ou None se for inválida."""
    os.makedirs(PASTA_FOTOS, exist_ok=True)

    try:
        # 1) confere se é mesmo uma imagem (ignora extensão e tipo informados)
        Image.open(arquivo_enviado.stream).verify()

        # 2) o verify() "gasta" o arquivo, então abrimos de novo para usar
        arquivo_enviado.stream.seek(0)
        imagem = Image.open(arquivo_enviado.stream)

        imagem = ImageOps.exif_transpose(imagem)   # corrige foto de celular "deitada"
        imagem = imagem.convert("RGB")
        imagem.thumbnail((LADO_MAXIMO, LADO_MAXIMO))

        nome = uuid.uuid4().hex + ".jpg"
        imagem.save(os.path.join(PASTA_FOTOS, nome), "JPEG", quality=82, optimize=True)
        return nome

    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
        return None

def apagar_arquivo(nome):
    """Apaga a foto do disco. Se já não exisitir, não faz nada"""
    caminho = os.path.join(PASTA_FOTOS, os.path.basename(nome))
    try:
        os.remove(caminho)
    except FileNotFoundError:
        pass