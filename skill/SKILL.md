---
name: evolution-whatsapp
description: Opera e controla o WhatsApp via Evolution API v2 no Fly.io (instância automatrix-wa), permitindo listar conversas, ler mensagens, enviar texto/mídia/áudio PTT, baixar arquivos e mídias descriptografadas e gerenciar grupos.
---

# Evolution API WhatsApp — Automatrix

Controlador do WhatsApp oficial da Automatrix via Evolution API v2.3.7 hospedada no Fly.io (`https://automatrix-evolution-wa.fly.dev`), conectado com banco PostgreSQL dedicado no Fly.io (`automatrix-evolution-db`).

## Arquitetura e Configuração

- **Endpoint da API:** `https://automatrix-evolution-wa.fly.dev`
- **Instância Ativa:** `automatrix-wa` (Status: `open`)
- **Configuração Segura Local:** `~/.config/automatrix/evolution.env` (`chmod 600`, nunca versionar chave)
- **Script CLI:** `/home/automatrix/.agents/skills/evolution-whatsapp/scripts/evolution_client.py`

## Capacidades Principais

1. **Status e Saúde:**
   - Verifica conexão com o WhatsApp Web e estado da sessão (`open`, `close`, `connecting`).
2. **Conversas e Contatos:**
   - Listar todas as conversas e contatos ativos com contagem de não lidas e busca por nome.
   - Ler mensagens históricas ou recentes com identificação de remetente, horário e tipo.
3. **Envio de Mensagens:**
   - Enviar texto para contatos individuais ou grupos (`@g.us`).
   - Enviar áudio gravado nativo (PTT / Voice Note com waveform).
   - Enviar imagens, vídeos, PDFs e documentos com legenda.
4. **Extração de Mídias e Áudios:**
   - Baixar qualquer áudio, vídeo, imagem ou arquivo recebido/enviado via `download-media <msg_id>`. A Evolution descriptografa diretamente da CDN do WhatsApp para base64/arquivo local.
   - Multiplexar e processar com `ffmpeg` ou transcrever com `AssemblyAI` / `Whisper` local.
5. **Grupos:**
   - Listar todos os grupos em que o número está inserido (atualmente 53 grupos identificados).
   - Enviar mensagens e menções para grupos.
   - Ler e filtrar mensagens de participantes.

## Comandos do CLI

O executável global está disponível como `evolution-wa` (ou via python):

```bash
# Verificar status da conexão
evolution-wa status

# Listar conversas recentes (com filtro opcional)
evolution-wa chats --limit 20
evolution-wa chats --search "Nome"

# Listar grupos
evolution-wa groups --limit 20

# Ler mensagens de um chat ou grupo
evolution-wa messages <REMOTE_JID> --limit 15

# Enviar texto (sempre confirmar antes de disparar externamente)
evolution-wa send-text <REMOTE_JID_OU_NUMERO> "Olá!"

# Enviar áudio gravado (PTT)
evolution-wa send-voice <REMOTE_JID_OU_NUMERO> "/caminho/audio.mp3"

# Enviar mídia (imagem/vídeo/documento)
evolution-wa send-media <REMOTE_JID_OU_NUMERO> "/caminho/doc.pdf" --type document --caption "Relatório"

# Baixar áudio ou mídia descriptografada de uma mensagem
evolution-wa download-media <MESSAGE_ID> --output "/caminho/saida.ogg"
```

## Regras de Segurança e Isolamento

- **Confirmação Prévia:** Disparos de mensagens em massa, campanhas ou contatos externos sensíveis exigem confirmação explícita com destino e texto antes da execução.
- **Segredos:** A chave da API fica protegida em `~/.config/automatrix/evolution.env` (`chmod 600`) e nunca deve ser exposta em logs ou respostas.
