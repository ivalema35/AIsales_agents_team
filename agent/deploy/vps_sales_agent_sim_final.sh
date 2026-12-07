# Server par chalta hai (vps_run.sh se):  bash agent/deploy/vps_run.sh agent/deploy/vps_sales_agent_sim_final.sh backend/scripts/sales_agent_sim.py agent/state/_scn_final.json
# Sales agent simulator: SIRF /root/_scn_final.json ke scenarios (asli model + asli KB, temp DB, NAKLI WhatsApp; live DB ko haath nahi lagta).
B=/home/sales.ivinfotech.com/aisales/backend
cd $B || exit 1
[ -f /root/sales_agent_sim.py ] && [ -f /root/_scn_final.json ] || { echo "upload missing: /root/sales_agent_sim.py or /root/_scn_final.json"; exit 1; }
export SIM_FILE=/root/_scn_final.json
./venv/bin/python /root/sales_agent_sim.py 2>&1
