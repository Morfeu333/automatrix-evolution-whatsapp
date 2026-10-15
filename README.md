# Automatrix Evolution API (Fly.io) & WhatsApp Skill

Infraestrutura de deploy da **Evolution API v2.3.7** hospedada no [Fly.io](https://fly.io) com banco PostgreSQL dedicado, acompanhada da skill de integração e cliente CLI para automação completa do WhatsApp via IA (Antigravity).

---

## 🏗️ Arquitetura

- **Hospedagem API:** Fly.io (`automatrix-evolution-wa.fly.dev`) na região São Paulo (`gru`).
- **Banco de Dados:** PostgreSQL dedicado no Fly.io (`automatrix-evolution-db.flycast:5432`).
- **Volume Persistente:** `evolution_data` montado em `/evolution/instances` para persistência das sessões do WhatsApp.
- **Instância Ativa:** `automatrix-wa`.
- **Cliente CLI & Skill:** `evolution-wa` (Python 3) integrado ao Antigravity e bash local.

---

## 📁 Estrutura do Repositório

```
.
├── fly.toml                  # Configuração de deploy da Evolution API v2 no Fly.io
├── .env.example              # Modelo de variáveis de ambiente
├── .gitignore                # Proteção contra vazamento de segredos e mídias
├── scripts/
│   └── evolution_client.py   # Cliente CLI completo com todas as chamadas da API
└── skill/
    └── SKILL.md              # Especificação da skill para agentes de IA
```

---

## 🚀 Como Fazer o Deploy no Fly.io

1. **Autenticar no Fly.io:**
   ```bash
   flyctl auth whoami
   ```

2. **Configurar os Segredos:**
   ```bash
   flyctl secrets set AUTHENTICATION_API_KEY="sua_chave" -a automatrix-evolution-wa
   flyctl secrets set DATABASE_CONNECTION_URI="postgresql://..." -a automatrix-evolution-wa
   ```

3. **Deploy:**
   ```bash
   flyctl deploy
   ```

---

## 💻 Instalação e Uso do Cliente CLI Local

1. **Configurar Credenciais do Cliente:**
   Crie o arquivo `~/.config/automatrix/evolution.env` com permissão restrita (`chmod 600`):
   ```bash
   EVOLUTION_BASE_URL=https://automatrix-evolution-wa.fly.dev
   EVOLUTION_API_KEY=sua_chave_aqui
   EVOLUTION_INSTANCE=automatrix-wa
   ```

2. **Instalar o Comando Global `evolution-wa`:**
   ```bash
   ln -sf $(pwd)/scripts/evolution_client.py ~/.local/bin/evolution-wa
   chmod +x ~/.local/bin/evolution-wa
   ```

3. **Comandos Principais:**
   ```bash
   # Status da conexão da instância
   evolution-wa status

   # Listar e buscar conversas
   evolution-wa chats --limit 20
   evolution-wa chats --search "Nome ou Número"

   # Listar grupos
   evolution-wa groups --limit 20

   # Ler histórico de mensagens
   evolution-wa messages <NUMERO_OU_JID> --limit 15

   # Enviar mensagem de texto
   evolution-wa send-text <NUMERO_OU_JID> "Olá!"

   # Enviar áudio nativo gravado (PTT / Voice Note)
   evolution-wa send-voice <NUMERO_OU_JID> "/caminho/audio.mp3"

   # Enviar documento, imagem ou vídeo
   evolution-wa send-media <NUMERO_OU_JID> "/caminho/doc.pdf" --type document --caption "Relatório"

   # Baixar e descriptografar mídia de mensagem recebida
   evolution-wa download-media <MESSAGE_ID> --output "/caminho/arquivo.ogg"
   ```

---

## 🔒 Segurança e Boas Práticas

- Nunca versione arquivos `.env`, chaves de API ou tokens de sessão.
- Mensagens para contatos externos sensíveis ou em lote exigem confirmação explícita.
- Mídias baixadas são processadas localmente e não são armazenadas no repositório.
