# Server par (vps_run.sh se), SIRF PADHTA HAI: aided.ivinfotech.com (live) aur aided.beta.ivinfotech.com ka project kya hai - folder, stack, git, services. .env / key / password ki VALUE kabhi print nahi hoti (sirf naam).
for D in /home/aided.ivinfotech.com /home/aided.beta.ivinfotech.com; do
  echo; echo "################ $D"
  ls -la --time-style=long-iso $D 2>/dev/null | head -25
  for A in $D/app $D/public_html; do [ -d "$A" ] && { echo "---- $A (depth 2, no node_modules/venv/.git)"; find $A -maxdepth 2 -not -path "*/node_modules*" -not -path "*/venv*" -not -path "*/.git/*" -not -path "*/__pycache__*" 2>/dev/null | head -70; }; done
done
APP=/home/aided.ivinfotech.com/app
echo; echo "==== file counts by type (live app)"; find $APP -type f -not -path "*/node_modules/*" -not -path "*/venv/*" -not -path "*/.git/*" 2>/dev/null | sed 's/.*\.//' | sort | uniq -c | sort -rn | head -12
echo "==== size"; du -sh $APP --exclude=node_modules --exclude=venv --exclude=.git 2>/dev/null
echo "==== docs (first lines)"
for f in $APP/README.md $APP/CLAUDE.md $APP/readme.md $APP/docs/README.md; do [ -f "$f" ] && { echo "---- $f"; head -60 "$f" | cut -c1-200; }; done
echo "==== dependency files"
for f in $APP/requirements.txt $APP/package.json $APP/composer.json; do [ -f "$f" ] && { echo "---- $f"; head -40 "$f" | cut -c1-160; }; done
echo "==== git (live app)"
cd $APP 2>/dev/null && git log --oneline -12 2>/dev/null; git status --short 2>/dev/null | head -8; git remote -v 2>/dev/null | head -2 | sed -E 's#(://)[^@/]*@#\1***@#'
echo "==== systemd units that mention aided"
for u in /etc/systemd/system/ai-dashboard.service /etc/systemd/system/ai-dashboard-tick.service; do echo "---- $u"; grep -v -i -E "password|secret|token|key=" $u | head -30 | cut -c1-200; done
echo "==== vhost (live) proxy / context lines"
grep -E "extprocessor|address|context|docRoot|vhRoot|proxy" /usr/local/lsws/conf/vhosts/aided.ivinfotech.com/vhost.conf 2>/dev/null | head -20
echo "==== env variable NAMES only"
for f in $APP/.env $APP/.env.production /home/aided.ivinfotech.com/.env; do [ -f "$f" ] && { echo "---- $f"; sed -E 's/=.*/=<hidden>/' "$f" | grep -v "^#" | head -40; }; done
echo "==== process on 6100"
ps -o pid,user,lstart,cmd -p $(ss -ltnp 2>/dev/null | grep ':6100 ' | sed -E 's/.*pid=([0-9]+).*/\1/' | head -1) 2>/dev/null | cut -c1-200
echo "==== /var/lib/aided-runner"; ls -la /var/lib/aided-runner 2>/dev/null | head -12
