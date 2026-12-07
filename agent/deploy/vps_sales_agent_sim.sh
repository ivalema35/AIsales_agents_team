# Server par chalta hai (vps_run.sh se):  bash agent/deploy/vps_run.sh agent/deploy/vps_sales_agent_sim.sh backend/scripts/sales_agent_sim.py [agent/state/_redteam_scenarios.json]
# Sales agent ka SIMULATOR: asli OpenAI model + asli KB, lekin temp database aur NAKLI WhatsApp (kisi ko kuch nahi jaata). Live DB ko haath nahi lagta.
# Agar /root/_redteam_scenarios.json upload hui hai to wahi scenarios chalte hain (SIM_FILE), warna built-in 18. vps_run har argument ko file samajhta hai.
B=/home/sales.ivinfotech.com/aisales/backend
cd $B || exit 1
[ -f /root/sales_agent_sim.py ] || { echo "upload missing: /root/sales_agent_sim.py"; exit 1; }
if [ -f /root/_redteam_scenarios.json ]; then export SIM_FILE=/root/_redteam_scenarios.json; fi
./venv/bin/python /root/sales_agent_sim.py ${SIM_ONLY:-} 2>&1
