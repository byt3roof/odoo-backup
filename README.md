# odoo-backup

Automated backup system for Odoo instances written in Go. Connects to remote servers via SSH, dumps PostgreSQL databases from Docker containers, archives the Odoo filestore, packages everything into a ZIP, uploads to S3-compatible storage and sends Discord notifications on success or failure.

---

## Features

- Fetches instance configurations from MongoDB
- Runs PostgreSQL dumps from remote Docker containers over SSH
- Downloads and extracts Odoo filestores over SSH
- Generates a JSON manifest with Odoo version, PostgreSQL version, and installed modules
- Packages all artifacts into a single ZIP archive
- Uploads to S3-compatible storage (tested with Cloudflare R2)
- Sends Discord webhook notifications with backup status and file size
- Concurrent dump/filestore/manifest operations per instance using goroutines
- AES-256-GCM encryption with Argon2-ID key derivation for stored credentials

---

## Project Structure

```
odoo-backup/
├── cmd/app/
│   └── main.go                    # Entry point
├── internal/
│   ├── config/
│   │   └── config.go              # Configuration loading from .env
│   ├── db/
│   │   ├── mongo.go               # MongoDB connection management
│   │   └── helpers.go             # MongoDB query helpers
│   └── services/
│       ├── backup/
│       │   ├── create_zip.go      # Backup orchestration (zip creation)
│       │   ├── create_pg_dump.go  # PostgreSQL dump via SSH
│       │   ├── get_filestore.go   # Filestore download via SSH
│       │   ├── create_manifest.go # Backup metadata generation
│       │   └── upload_to_s3.go    # S3 upload
│       ├── notifications/
│       │   └── webhook.go         # Discord webhook notifications
│       ├── security/
│       │   └── encryption.go      # AES-GCM encryption/decryption
│       └── ssh/
│           └── connect_to_server.go # SSH client wrapper
├── go.mod
├── go.sum
└── .env                           # Environment configuration (not committed)
```

---

## Prerequisites

- Go 1.24+
- Access to a remote server running Odoo in Docker (SSH)
- MongoDB cluster with instance configuration documents
- S3-compatible storage (AWS S3, Cloudflare R2, etc.)
- Discord webhook URL for notifications

---

## Configuration

Create a `.env` file in the project root with the following variables:

```env
# SSH connection to the remote Odoo server
SSH_USER=root
SSH_PASSWORD=your_ssh_password
REMOTE_ADDR=your.server.ip:22

# Encryption (used for database passwords stored in MongoDB)
PASSWORD=your-master-password
SALT=your-salt

# MongoDB
MONGO_URI=mongodb+srv://user:password@cluster.mongodb.net/?retryWrites=true&w=majority

# Discord webhook for notifications
DISCORD_WEBHOOK=https://discord.com/api/webhooks/...

# S3-compatible storage
BUCKET_NAME=odoo-backups
ACCESS_KEY_ID=your_access_key
SECRET_ACCESS_KEY=your_secret_key
S3_ENDPOINT=https://your-account.r2.cloudflarestorage.com
```

### MongoDB Instance Document Schema

Each document in the `odoo.instances` collection must contain:

```json
{
  "instance": "client-name",
  "db_container_name": "postgres_container",
  "odoo_db": "database_name",
  "db_password": "<AES-GCM encrypted password>",
  "filestore_path": "/opt/odoo/filestore/database_name"
}
```

Database passwords must be encrypted using the same `PASSWORD` and `SALT` values configured in `.env`. See `internal/services/security/encryption.go` for the encryption scheme.

---

## Build & Run

```bash
# Build
go build -o odoo-backup ./cmd/app

# Run
./odoo-backup
```

The binary reads `.env` from the working directory, connects to MongoDB, and processes instances sequentially.

---

## How It Works

For each Odoo instance, the following steps run:

1. **Fetch configuration** from MongoDB (`odoo.instances`)
2. **Decrypt** the stored database password (Argon2-ID + AES-256-GCM)
3. **Run in parallel** (3 goroutines):
   - `CreatePgDump` — SSH into the server, run `pg_dump` inside the Docker container, stream output to `dump.sql`
   - `GetFilestore` — SSH, tar/gzip the filestore path, stream and extract to `./filestore/`
   - `CreateManifest` — SSH, query PostgreSQL for version and installed Odoo modules, write `manifest.json`
4. **Create ZIP** — package `dump.sql`, `filestore/`, and `manifest.json` into `{instance}_{date}_backup.zip`
5. **Upload to S3** — upload the ZIP under the `backups/` prefix
6. **Notify Discord** — send an embed with instance name, backup size, and status
7. **Cleanup** — remove `dump.sql`, `manifest.json`, and `filestore/`

### Backup ZIP Contents

```
{instance}_{YYYY-MM-DD}_backup.zip
├── dump.sql          # Full PostgreSQL dump
├── manifest.json     # Odoo version, PG version, installed modules
└── filestore/        # Odoo filestore directory tree
```

---

## Security

- Database passwords are never stored in plaintext. They are encrypted with **AES-256-GCM** before being written to MongoDB.
- Encryption keys are derived from `PASSWORD` + `SALT` using **Argon2-ID**.
- SSH authentication uses password-based auth over a standard SSH connection.

---

## Dependencies

| Package | Purpose |
|---------|---------|
| `go.mongodb.org/mongo-driver/v2` | MongoDB client |
| `github.com/aws/aws-sdk-go-v2` | S3-compatible storage uploads |
| `github.com/joho/godotenv` | `.env` file loading |
| `golang.org/x/crypto` | Argon2, AES-GCM, SSH client |
| `github.com/klauspost/compress` | Gzip compression |
| `github.com/robfig/cron/v3` | Cron scheduling (available, not yet wired) |

---

## Notifications

Discord notifications are sent as rich embeds:

- **Green** — backup completed successfully, includes backup file size
- **Red** — backup failed, includes error details and instance name

If MongoDB is unreachable on startup, a failure notification is sent and the process exits.
