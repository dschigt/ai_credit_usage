cat > docs/REBUILD_FROM_SCRATCH.md <<'EOF'
# AI Credit Usage - Rebuild From Scratch

## Project facts

Project name: ai_credit_usage  
Source path: /media/extHDD/python/ai_credit_usage  
Runtime path: /opt/ai_credit_usage  
Runtime path type: symlink to source path  
Service: ai_credit_usage.service  
Env file: /etc/ai_credit_usage.env  
Port: 5009  
Database: ai_credit_usage  
Database user: sa-creditspender  
Python entrypoint: wsgi:app  

## Rebuild steps

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip mariadb-server ufw git curl rsync
