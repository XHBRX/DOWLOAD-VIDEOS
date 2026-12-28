import os
import shutil
import tempfile
from urllib.parse import urlparse

import yt_dlp
from flask import Flask, jsonify, request, send_file, send_from_directory

app = Flask(__name__, static_folder="static")

SITES = {
    "youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com",
    "youtu.be", "twitter.com", "www.twitter.com", "mobile.twitter.com",
    "x.com", "www.x.com", "instagram.com", "www.instagram.com",
}


def link_valido(url):
    try:
        p = urlparse(url)
    except ValueError:
        return False
    return p.scheme in ("http", "https") and (p.hostname or "").lower() in SITES


@app.get("/")
def inicio():
    return send_from_directory("static", "index.html")


@app.post("/api/baixar")
def baixar():
    dados = request.get_json(silent=True) or {}
    url = (dados.get("url") or "").strip()
    formato = dados.get("formato", "mp3")

    if not link_valido(url):
        return jsonify(erro="Cole um link do YouTube, Instagram ou Twitter/X."), 400

    pasta = tempfile.mkdtemp()
    opcoes = {
        "outtmpl": os.path.join(pasta, "%(title).80s.%(ext)s"),
        "noplaylist": True,
        "quiet": True,
    }
    if formato == "video":
        # junta vídeo + áudio em mp4 (precisa do ffmpeg)
        opcoes["format"] = "bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]/bv*+ba/b"
        opcoes["merge_output_format"] = "mp4"
    else:
        opcoes["format"] = "bestaudio/best"
        if formato == "mp3":  # precisa do ffmpeg
            opcoes["postprocessors"] = [
                {"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "192"}
            ]

    try:
        with yt_dlp.YoutubeDL(opcoes) as ydl:
            ydl.extract_info(url, download=True)
        arquivo = os.listdir(pasta)[0]
    except Exception:
        shutil.rmtree(pasta, ignore_errors=True)
        return jsonify(erro="Não foi possível baixar o áudio. Confira se o link tem vídeo e é público."), 500

    resposta = send_file(os.path.join(pasta, arquivo), as_attachment=True, download_name=arquivo)
    resposta.call_on_close(lambda: shutil.rmtree(pasta, ignore_errors=True))
    return resposta


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
