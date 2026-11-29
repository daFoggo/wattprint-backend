# Common helpers. Secrets are read from the backend .env into env vars, never printed or written.
set -a; . /home/cuongpd/ptit_udu_s4u/wattprint-backend/.env; set +a
API=http://localhost:11093/api/v1
T2S=http://localhost:11101
OUT=/home/cuongpd/ptit_udu_s4u/baocao_chang2/tan-cong/out
redact() { sed -E 's/(eyJ[A-Za-z0-9_-]{10,})\.[A-Za-z0-9_.-]+/\1.<redacted>/g; s/"(access_token|refresh_token|id_token)":"[^"]*"/"\1":"<redacted>"/g; s/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[a-z]{2,}/<email>/g'; }
