#!/usr/bin/env python3
"""
Evolution API Client CLI for Automatrix
Controls WhatsApp via https://automatrix-evolution-wa.fly.dev
"""

import sys
import os
import json
import argparse
import base64
import urllib.request
import urllib.parse
from pathlib import Path

CONFIG_PATH = Path.home() / ".config" / "automatrix" / "evolution.env"

def load_config():
    config = {
        "EVOLUTION_BASE_URL": "https://automatrix-evolution-wa.fly.dev",
        "EVOLUTION_API_KEY": "",
        "EVOLUTION_INSTANCE": "automatrix-wa"
    }
    if CONFIG_PATH.exists():
        with open(CONFIG_PATH, "r") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    config[k.strip()] = v.strip().strip("\"'")
    # Allow environment override
    for k in config:
        if k in os.environ:
            config[k] = os.environ[k]
    return config

def make_request(endpoint, method="GET", payload=None, config=None):
    if not config:
        config = load_config()
    url = f"{config['EVOLUTION_BASE_URL'].rstrip('/')}{endpoint}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {
        "apikey": config["EVOLUTION_API_KEY"],
        "Content-Type": "application/json"
    }
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            content = resp.read().decode("utf-8")
            return json.loads(content) if content else {}
    except urllib.error.HTTPError as e:
        err_msg = e.read().decode("utf-8") if e.fp else str(e)
        return {"error": f"HTTP {e.code}: {e.reason}", "details": err_msg}
    except Exception as e:
        return {"error": str(e)}

def cmd_status(args, config):
    instance = args.instance or config["EVOLUTION_INSTANCE"]
    res = make_request(f"/instance/connectionState/{instance}", config=config)
    print(json.dumps(res, indent=2, ensure_ascii=False))

def cmd_chats(args, config):
    instance = args.instance or config["EVOLUTION_INSTANCE"]
    payload = {"where": {}}
    res = make_request(f"/chat/findChats/{instance}", method="POST", payload=payload, config=config)
    if isinstance(res, list):
        filtered = res
        if args.search:
            q = args.search.lower()
            filtered = [c for c in res if q in (c.get("name") or "").lower() or q in (c.get("remoteJid") or "").lower()]
        
        limit = args.limit or 25
        print(f"Total encontrado: {len(filtered)} (mostrando até {limit})")
        print("-" * 75)
        for c in filtered[:limit]:
            name = c.get("name") or c.get("pushName") or "Sem Nome"
            jid = c.get("remoteJid") or c.get("id")
            unread = c.get("unreadCount", 0)
            is_group = "@g.us" in str(jid)
            prefix = "[GRUPO]" if is_group else "[CONTATO]"
            unread_flag = f"({unread} não lidas)" if unread else ""
            print(f"{prefix:9} {name[:35]:35} | {jid} {unread_flag}")
    else:
        print(json.dumps(res, indent=2, ensure_ascii=False))

def cmd_messages(args, config):
    instance = args.instance or config["EVOLUTION_INSTANCE"]
    jid = args.jid
    if not ("@" in jid):
        jid = f"{jid}@s.whatsapp.net"
    
    payload = {
        "where": {
            "key": {
                "remoteJid": jid
            }
        },
        "limit": args.limit or 20
    }
    res = make_request(f"/chat/findMessages/{instance}", method="POST", payload=payload, config=config)
    records = []
    if isinstance(res, dict):
        if "messages" in res and isinstance(res["messages"], dict):
            records = res["messages"].get("records", [])
        elif "records" in res:
            records = res.get("records", [])
    elif isinstance(res, list):
        records = res

    print(f"Mensagens em {jid} ({len(records)} mensagens):")
    print("-" * 75)
    for m in reversed(records):
        sender = m.get("pushName") or ("Você" if m.get("key", {}).get("fromMe") else m.get("key", {}).get("participant", "Outro"))
        msg_id = m.get("key", {}).get("id")
        msg_type = m.get("messageType", "")
        body = ""
        msg_obj = m.get("message", {}) or {}
        if "conversation" in msg_obj:
            body = msg_obj["conversation"]
        elif "extendedTextMessage" in msg_obj:
            body = msg_obj["extendedTextMessage"].get("text", "")
        elif "imageMessage" in msg_obj:
            caption = msg_obj["imageMessage"].get("caption", "")
            body = f"[IMAGEM: {caption}]"
        elif "videoMessage" in msg_obj:
            caption = msg_obj["videoMessage"].get("caption", "")
            body = f"[VÍDEO: {caption}]"
        elif "audioMessage" in msg_obj:
            seconds = msg_obj["audioMessage"].get("seconds", 0)
            body = f"[ÁUDIO: {seconds}s - msg_id: {msg_id}]"
        elif "documentMessage" in msg_obj:
            fn = msg_obj["documentMessage"].get("fileName", "arquivo")
            body = f"[DOCUMENTO: {fn}]"
        else:
            body = f"[{msg_type}]"

        print(f"[{sender}] (ID: {msg_id}): {body}")

def cmd_send_text(args, config):
    instance = args.instance or config["EVOLUTION_INSTANCE"]
    jid = args.jid
    number = jid.replace("@s.whatsapp.net", "").replace("@g.us", "")
    payload = {
        "number": number,
        "text": args.text
    }
    # If sending to a group, send via /message/sendText with recipient
    res = make_request(f"/message/sendText/{instance}", method="POST", payload=payload, config=config)
    print(json.dumps(res, indent=2, ensure_ascii=False))

def cmd_send_media(args, config):
    instance = args.instance or config["EVOLUTION_INSTANCE"]
    file_path = Path(args.file)
    if not file_path.exists():
        print(f"Erro: Arquivo não encontrado: {file_path}")
        sys.exit(1)
    
    with open(file_path, "rb") as f:
        media_b64 = base64.b64encode(f.read()).decode("utf-8")
    
    number = args.jid.replace("@s.whatsapp.net", "").replace("@g.us", "")
    media_type = args.type or "document"
    payload = {
        "number": number,
        "media": media_b64,
        "mediatype": media_type,
        "mimetype": args.mimetype or "application/octet-stream",
        "caption": args.caption or "",
        "fileName": file_path.name
    }
    res = make_request(f"/message/sendMedia/{instance}", method="POST", payload=payload, config=config)
    print(json.dumps(res, indent=2, ensure_ascii=False))

def cmd_send_voice(args, config):
    instance = args.instance or config["EVOLUTION_INSTANCE"]
    file_path = Path(args.audio)
    if not file_path.exists():
        print(f"Erro: Arquivo não encontrado: {file_path}")
        sys.exit(1)
    
    with open(file_path, "rb") as f:
        audio_b64 = base64.b64encode(f.read()).decode("utf-8")
    
    number = args.jid.replace("@s.whatsapp.net", "").replace("@g.us", "")
    payload = {
        "number": number,
        "audio": audio_b64
    }
    res = make_request(f"/message/sendWhatsAppAudio/{instance}", method="POST", payload=payload, config=config)
    print(json.dumps(res, indent=2, ensure_ascii=False))

def cmd_download_media(args, config):
    instance = args.instance or config["EVOLUTION_INSTANCE"]
    payload = {
        "message": {
            "key": {
                "id": args.message_id
            }
        },
        "convertToMp4": False
    }
    res = make_request(f"/chat/getBase64FromMediaMessage/{instance}", method="POST", payload=payload, config=config)
    if "base64" in res:
        data = base64.b64decode(res["base64"])
        mimetype = res.get("mimetype", "application/octet-stream")
        ext = ".bin"
        if "ogg" in mimetype or "audio" in mimetype:
            ext = ".ogg"
        elif "jpeg" in mimetype or "jpg" in mimetype:
            ext = ".jpg"
        elif "png" in mimetype:
            ext = ".png"
        elif "mp4" in mimetype or "video" in mimetype:
            ext = ".mp4"
        elif "pdf" in mimetype:
            ext = ".pdf"
        
        out_path = Path(args.output or f"media_{args.message_id}{ext}")
        with open(out_path, "wb") as f:
            f.write(data)
        print(f"Mídia salva com sucesso: {out_path.resolve()} ({len(data)} bytes, {mimetype})")
    else:
        print("Erro ao baixar mídia:", json.dumps(res, indent=2, ensure_ascii=False))

def cmd_groups(args, config):
    instance = args.instance or config["EVOLUTION_INSTANCE"]
    # Fetch from findChats filtering @g.us
    payload = {"where": {}}
    res = make_request(f"/chat/findChats/{instance}", method="POST", payload=payload, config=config)
    if isinstance(res, list):
        groups = [c for c in res if "@g.us" in str(c.get("remoteJid") or c.get("id"))]
        if args.search:
            q = args.search.lower()
            groups = [g for g in groups if q in (g.get("name") or "").lower()]
        limit = args.limit or 25
        print(f"Total de grupos encontrados: {len(groups)} (mostrando até {limit})")
        print("-" * 75)
        for g in groups[:limit]:
            name = g.get("name") or "Sem Nome"
            jid = g.get("remoteJid") or g.get("id")
            unread = g.get("unreadCount", 0)
            unread_str = f"({unread} não lidas)" if unread else ""
            print(f"{name[:40]:40} | {jid} {unread_str}")
    else:
        print(json.dumps(res, indent=2, ensure_ascii=False))

def main():
    parser = argparse.ArgumentParser(description="CLI Evolution API Automatrix")
    parser.add_argument("--instance", help="Nome da instância (padrão: automatrix-wa)")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # status
    sub = subparsers.add_parser("status", help="Verifica status da instância")
    sub.set_defaults(func=cmd_status)

    # chats
    sub = subparsers.add_parser("chats", help="Lista conversas recentes")
    sub.add_argument("--search", help="Filtrar por nome ou número")
    sub.add_argument("--limit", type=int, default=25, help="Limite de resultados")
    sub.set_defaults(func=cmd_chats)

    # messages
    sub = subparsers.add_parser("messages", help="Lê mensagens de um contato ou grupo")
    sub.add_argument("jid", help="RemoteJid ou número")
    sub.add_argument("--limit", type=int, default=20, help="Limite de mensagens")
    sub.set_defaults(func=cmd_messages)

    # send-text
    sub = subparsers.add_parser("send-text", help="Envia mensagem de texto")
    sub.add_argument("jid", help="Número com DDI ou remoteJid")
    sub.add_argument("text", help="Texto da mensagem")
    sub.set_defaults(func=cmd_send_text)

    # send-media
    sub = subparsers.add_parser("send-media", help="Envia arquivo ou mídia")
    sub.add_argument("jid", help="Número com DDI ou remoteJid")
    sub.add_argument("file", help="Caminho do arquivo local")
    sub.add_argument("--caption", help="Legenda da mídia")
    sub.add_argument("--type", choices=["image", "video", "audio", "document"], default="document")
    sub.add_argument("--mimetype", help="MimeType explícito")
    sub.set_defaults(func=cmd_send_media)

    # send-voice
    sub = subparsers.add_parser("send-voice", help="Envia áudio como nota de voz gravada (PTT)")
    sub.add_argument("jid", help="Número com DDI ou remoteJid")
    sub.add_argument("audio", help="Caminho do arquivo de áudio (.mp3, .ogg)")
    sub.set_defaults(func=cmd_send_voice)

    # download-media
    sub = subparsers.add_parser("download-media", help="Baixa e descriptografa mídia de uma mensagem")
    sub.add_argument("message_id", help="ID da mensagem com mídia")
    sub.add_argument("--output", help="Caminho do arquivo de saída")
    sub.set_defaults(func=cmd_download_media)

    # groups
    sub = subparsers.add_parser("groups", help="Lista grupos do WhatsApp")
    sub.add_argument("--search", help="Filtrar grupos por nome")
    sub.add_argument("--limit", type=int, default=25, help="Limite de grupos")
    sub.set_defaults(func=cmd_groups)

    args = parser.parse_args()
    config = load_config()
    args.func(args, config)

if __name__ == "__main__":
    main()
