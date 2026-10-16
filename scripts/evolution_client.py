#!/usr/bin/env python3
"""
Evolution API Client CLI — Automatrix
Gerenciador completo de instâncias, chats, mensagens e mídias do WhatsApp.
"""

import os
import sys
import json
import base64
import argparse
import urllib.request
import urllib.error
from pathlib import Path

CONFIG_PATH = Path.home() / ".config" / "automatrix" / "evolution.env"

def load_config():
    if not CONFIG_PATH.exists():
        print(f"Erro: Arquivo de configuração não encontrado em {CONFIG_PATH}", file=sys.stderr)
        sys.exit(1)
    
    config = {}
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, val = line.split("=", 1)
                config[key.strip()] = val.strip().strip('"').strip("'")
    
    required = ["EVOLUTION_BASE_URL", "EVOLUTION_API_KEY", "EVOLUTION_INSTANCE"]
    for req in required:
        if req not in config:
            print(f"Erro: Variável obrigatória '{req}' ausente em {CONFIG_PATH}", file=sys.stderr)
            sys.exit(1)
            
    return config

def make_request(endpoint, method="GET", payload=None, config=None):
    if not config:
        config = load_config()
    
    url = f"{config['EVOLUTION_BASE_URL']}{endpoint}"
    headers = {
        "apikey": config["EVOLUTION_API_KEY"],
        "Content-Type": "application/json"
    }
    
    data = json.dumps(payload).encode("utf-8") if payload else None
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

def cmd_instances(args, config):
    res = make_request("/instance/fetchInstances", config=config)
    if isinstance(res, list):
        print(f"Total de instâncias: {len(res)}")
        print("-" * 75)
        for inst in res:
            name = inst.get("name") or inst.get("instanceName")
            status = inst.get("connectionStatus") or inst.get("status")
            owner = inst.get("ownerJid") or inst.get("number") or "Não conectado"
            integration = inst.get("integration", "WHATSAPP-BAILEYS")
            print(f"• {name:20} | Status: {status:12} | Número: {owner:25} | ({integration})")
    else:
        print(json.dumps(res, indent=2, ensure_ascii=False))

def cmd_create_instance(args, config):
    payload = {
        "instanceName": args.name,
        "token": "",
        "qrcode": not bool(args.number),
        "integration": "WHATSAPP-BAILEYS"
    }
    if args.number:
        clean_num = args.number.replace("+", "").replace("-", "").replace(" ", "")
        payload["number"] = clean_num

    print(f"Criando instância '{args.name}'...")
    res = make_request("/instance/create", method="POST", payload=payload, config=config)
    print(json.dumps(res, indent=2, ensure_ascii=False))
    
    # Se gerou qrcode ou pairing code direto
    if "qrcode" in res and isinstance(res["qrcode"], dict):
        qr_b64 = res["qrcode"].get("base64")
        code = res["qrcode"].get("code")
        pairing = res["qrcode"].get("pairingCode")
        if pairing:
            print(f"\n🔑 Código de Conexão (Pairing Code): {pairing}")
        if qr_b64:
            clean_b64 = qr_b64.split(",")[-1]
            out_file = Path(f"/tmp/qrcode_{args.name}.png")
            with open(out_file, "wb") as f:
                f.write(base64.b64decode(clean_b64))
            print(f"📱 QR Code salvo em: {out_file.resolve()}")

def cmd_connect(args, config):
    instance = args.name
    endpoint = f"/instance/connect/{instance}"
    if args.number:
        clean_num = args.number.replace("+", "").replace("-", "").replace(" ", "")
        endpoint += f"?number={clean_num}"

    print(f"Solicitando conexão para instância '{instance}'...")
    res = make_request(endpoint, config=config)
    
    # Exibe informações de conexão
    pairing = res.get("pairingCode")
    base64_qr = res.get("base64")
    code = res.get("code")
    state = res.get("instance", {}).get("state") or res.get("state")
    
    if state == "open":
        print(f"✅ Instância '{instance}' já está conectada e aberta!")
        return

    if pairing:
        print("\n" + "="*50)
        print(f"🔑 CÓDIGO DE PAREAMENTO (8 DÍGITOS): {pairing}")
        print("="*50)
        print("No WhatsApp: Menu (3 pontos) -> Aparelhos conectados -> Conectar aparelho -> Conectar com número de telefone -> Digite este código.")
    
    if base64_qr:
        clean_b64 = base64_qr.split(",")[-1]
        out_file = Path(f"/tmp/qrcode_{instance}.png")
        with open(out_file, "wb") as f:
            f.write(base64.b64decode(clean_b64))
        print("\n" + "="*50)
        print(f"📱 QR CODE SALVO EM: {out_file.resolve()}")
        print("="*50)
        print("Abra a imagem e escaneie com seu WhatsApp (Aparelhos conectados -> Conectar aparelho).")

    if not pairing and not base64_qr:
        print(json.dumps(res, indent=2, ensure_ascii=False))

def cmd_delete_instance(args, config):
    instance = args.name
    print(f"Deletando instância '{instance}'...")
    res = make_request(f"/instance/delete/{instance}", method="DELETE", config=config)
    print(json.dumps(res, indent=2, ensure_ascii=False))

def cmd_logout_instance(args, config):
    instance = args.name
    print(f"Desconectando WhatsApp da instância '{instance}'...")
    res = make_request(f"/instance/logout/{instance}", method="DELETE", config=config)
    print(json.dumps(res, indent=2, ensure_ascii=False))

def cmd_restart_instance(args, config):
    instance = args.name
    print(f"Reiniciando instância '{instance}'...")
    res = make_request(f"/instance/restart/{instance}", method="PUT", config=config)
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
            unread_str = f"({unread} não lidas)" if unread else ""
            print(f"{name[:35]:35} | {jid:30} {unread_str}")
    else:
        print(json.dumps(res, indent=2, ensure_ascii=False))

def cmd_messages(args, config):
    instance = args.instance or config["EVOLUTION_INSTANCE"]
    jid = args.jid
    if "@" not in jid:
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
    messages = []
    if isinstance(res, dict):
        if "messages" in res and isinstance(res["messages"], dict):
            messages = res["messages"].get("records", [])
        elif "records" in res:
            messages = res.get("records", [])
    elif isinstance(res, list):
        messages = res
    
    print(f"Mensagens em {jid} ({len(messages)} mensagens):")
    print("-" * 75)
    for m in reversed(messages):
        key = m.get("key", {})
        from_me = key.get("fromMe", False)
        sender = "Você" if from_me else (m.get("pushName") or "Contato")
        msg_id = key.get("id")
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

    # instances
    sub = subparsers.add_parser("instances", help="Lista todas as instâncias existentes")
    sub.set_defaults(func=cmd_instances)

    # create-instance
    sub = subparsers.add_parser("create-instance", help="Cria uma nova instância")
    sub.add_argument("name", help="Nome da nova instância")
    sub.add_argument("--number", help="Número com DDI para pairing code (ex: 5511999999999)")
    sub.set_defaults(func=cmd_create_instance)

    # connect
    sub = subparsers.add_parser("connect", help="Gera QR Code ou Pairing Code para conectar")
    sub.add_argument("name", help="Nome da instância a conectar")
    sub.add_argument("--number", help="Número com DDI para gerar Pairing Code de 8 dígitos")
    sub.set_defaults(func=cmd_connect)

    # delete-instance
    sub = subparsers.add_parser("delete-instance", help="Deleta uma instância")
    sub.add_argument("name", help="Nome da instância a deletar")
    sub.set_defaults(func=cmd_delete_instance)

    # logout-instance
    sub = subparsers.add_parser("logout-instance", help="Desconecta WhatsApp da instância")
    sub.add_argument("name", help="Nome da instância")
    sub.set_defaults(func=cmd_logout_instance)

    # restart-instance
    sub = subparsers.add_parser("restart-instance", help="Reinicia a instância")
    sub.add_argument("name", help="Nome da instância")
    sub.set_defaults(func=cmd_restart_instance)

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
