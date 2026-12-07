# Server par chalta hai (vps_run.sh se):  bash agent/deploy/vps_run.sh agent/deploy/vps_sales_agent_sim_builtin.sh backend/scripts/sales_agent_sim.py
# Sales agent simulator ke BUILT-IN scenarios (SIM_FILE ke bina): asli model + asli KB, temp DB, NAKLI WhatsApp. Live DB ko haath nahi lagta.
B=/home/sales.ivinfotech.com/aisales/backend
cd $B || exit 1
[ -f /root/sales_agent_sim.py ] || { echo "upload missing: /root/sales_agent_sim.py"; exit 1; }
unset SIM_FILE
./venv/bin/python /root/sales_agent_sim.py ${SIM_ONLY:-} 2>&1
