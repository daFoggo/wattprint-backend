#!/bin/bash
# Repo nginx config vs the one installed on the host, and any limit_req.
for s in api auth; do echo "== diff repo vs installed nginx: $s"; diff /home/cuongpd/ptit_udu_s4u/wattprint-backend/deploy/nginx/$s.wattprint.ptitai.org /etc/nginx/sites-available/$s.wattprint.ptitai.org; done
grep -c limit_req /etc/nginx/sites-available/*wattprint* /etc/nginx/nginx.conf
