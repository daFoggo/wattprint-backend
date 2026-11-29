#!/bin/bash
# Read-only catalog and COUNT queries on the dev database (as the container's superuser over the
# local socket). No household row is selected: only counts and column names.
. "$(dirname "$0")/lib.sh"
q() { docker exec wattprint-db psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -P pager=off -c "$1"; }
echo "== tables that hold a home_id or user_id and are NOT touched by erase_home_history (erase.py:15-22 lists 5 derived tables + readings, estimates, 6 caggs)"
q "select table_name, string_agg(column_name, ',') cols from information_schema.columns where table_schema='public' and column_name in ('home_id','user_id','series_id') and table_name not in ('tb_device_cycle','tb_alert','tb_expect_hourly','tb_forecast_snapshot','tb_suggestion','tb_reading','tb_device_estimate') group by 1 order by 1"
echo "== rows that survive an erase of history (counts only)"
q "select 'ai_tool_call' t, count(*) from ai.ai_tool_call union all select 'ai_message', count(*) from ai.ai_message union all select 'tb_notification_log', count(*) from tb_notification_log union all select 'tb_savings_measure', count(*) from tb_savings_measure union all select 'tb_inference_run', count(*) from tb_inference_run union all select 'tb_outbound_log', count(*) from tb_outbound_log union all select 'tb_scope_token (all)', count(*) from tb_scope_token union all select 'tb_scope_token expired >1 day', count(*) from tb_scope_token where expires_at < now() - interval '1 day'"
echo "== oldest rows of the leftover stores (date only)"
q "select 'ai_tool_call' t, min(created_at)::date oldest from ai.ai_tool_call union all select 'ai_message', min(created_at)::date from ai.ai_message union all select 'tb_outbound_log', min(created_at)::date from tb_outbound_log" 2>&1 | head -12
echo "== retention and compression policies"
q "select hypertable_name, proc_name, config->>'drop_after' drop_after, config->>'compress_after' compress_after from timescaledb_information.jobs where proc_name in ('policy_retention','policy_compression') order by 1,2"
echo "== roles and what the copilot role can read (names only)"
q "select grantee, table_name, privilege_type from information_schema.role_table_grants where grantee='wattprint_copilot_ro' and table_schema='copilot_ro' order by 2 limit 40"
q "select grantee, count(*) from information_schema.role_table_grants where grantee='wattprint_copilot_ro' and table_schema<>'copilot_ro' group by 1"
echo "== login roles and superuser flags"
q "select rolname, rolsuper, rolcanlogin, rolconnlimit from pg_roles where rolname like 'wattprint%' or rolname='postgres' order by 1"
echo "== pg_hba (who may connect from where)"
docker exec wattprint-db sh -c "grep -v '^#' \$PGDATA/pg_hba.conf | grep -v '^$'"
echo "== backups: cron, scripts, dumps"
crontab -l 2>&1 | grep -i "dump\|backup" || echo "no backup line in this user's crontab"
ls /home/cuongpd/ptit_udu_s4u/wattprint-backend/scripts | grep -i "backup\|dump" || echo "no backup or dump script in wattprint-backend/scripts"
echo "== age of leftover stores (dates only; is the nightly cleanup running?)"
q "select 'ai_tool_call (via message)' t, min(m.created_at)::date oldest, now()::date today from ai.ai_tool_call c join ai.ai_message m on m.id=c.message_id union all select 'ai_message', min(created_at)::date, now()::date from ai.ai_message union all select 'tb_notification_log', min(sent_at)::date, now()::date from tb_notification_log union all select 'tb_outbound_log', min(created_at)::date, now()::date from tb_outbound_log union all select 'tb_inference_run', min(started_at)::date, now()::date from tb_inference_run"
echo "== RETENTION_TIERS flag in the backend env (value only)"
grep -n "RETENTION_TIERS" /home/cuongpd/ptit_udu_s4u/wattprint-backend/.env /home/cuongpd/ptit_udu_s4u/wattprint-backend/docker-compose.yml | sed 's/=.*:-/ default /'
