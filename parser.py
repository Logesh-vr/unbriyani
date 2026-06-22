import os
import sys
import re
from datetime import datetime, timedelta

# Reconfigure stdout/stderr on Windows to avoid UnicodeEncodeErrors when printing emojis
if sys.platform.startswith('win'):
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='ignore')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='ignore')

# Reference date: uses today's date so inactivity days stay accurate
CURRENT_DATE = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)

PROJECT_KEYWORDS = [
    'code', 'git', 'github', 'repo', 'repository', 'api', 'docker', 'kubernetes', 'k8s', 
    'db', 'database', 'backend', 'frontend', 'react', 'nextjs', 'python', 'javascript', 
    'deploy', 'bug', 'error', 'merge', 'pull', 'commit', 'test', 'npm', 'pip', 'server', 
    'route', 'host', 'build', 'design', 'aws', 'gemini', 'llm', 'ai', 'model', 'prompt', 
    'hackathon', 'project', 'task', 'deadline', 'submit', 'presentation', 'ppt', 'demo', 
    'figma', 'ui', 'ux', 'auth', 'login', 'framer', 'tailwind', 'steganography', 'crypt', 
    'crypta', 'chitra', 'vaanthuli', 'orbital', 'space', 'nasa', 'greenops', 'readme', 
    'vcf', 'app', 'android', 'ios', 'flutter', 'client', 'hosting', 'cloud', 'endpoint', 
    'run dev', 'dev server', 'npm run', 'setup', 'config', 'install', 'package', 'library', 
    'debugger', 'debugging', 'console', 'log', 'exception', 'stack', 'pipeline', 'workflow', 
    'automate', 'automation', 'parser', 'parse', 'json', 'yaml', 'xml', 'html', 'css', 
    'steg', 'encrypt', 'decrypt', 'encryption', 'decryption', 'cipher', 'key', 'token', 
    'jwt', 'security'
]

COMMITMENT_PATTERNS = [
    r"\bi will\b", r"\bi'll\b", r"\bim gonna\b", r"\bi'm gonna\b", r"\bgonna\b",
    r"\bwe will\b", r"\bwe'll\b", r"\bpromise to\b", r"\bpromised to\b",
    r"\bdeadline\b", r"\btarget is\b", r"\bcomplete it by\b", r"\bfinish it by\b"
]

COMPLETION_PATTERNS = [
    r"\bim done\b", r"\bi'm done\b", r"\bdone with\b", r"\bcompleted\b", r"\bfinished\b", r"\bwe done\b"
]

# Map the WhatsApp export alias "." to Logesh's real name
SENDER_ALIASES = {
    '.': 'Logesh (You)',
}

def find_chat_file():
    """Search for the WhatsApp chat .txt export in the root folder first,
    then fall back to Whatsapp_chat/ subfolder. Picks the largest .txt file."""
    candidates = []
    # Check root folder
    for f in os.listdir('.'):
        if f.endswith('.txt') and 'WhatsApp Chat' in f:
            candidates.append(f)
    # Check Whatsapp_chat subfolder
    if os.path.exists('Whatsapp_chat'):
        for f in os.listdir('Whatsapp_chat'):
            if f.endswith('.txt'):
                candidates.append(os.path.join('Whatsapp_chat', f))
    if not candidates:
        return None
    # Return the largest file (most complete export)
    return max(candidates, key=lambda p: os.path.getsize(p))

def parse_date(date_str):
    try:
        parts = date_str.split('/')
        m = int(parts[0])
        d = int(parts[1])
        y = 2000 + int(parts[2])
        return datetime(y, m, d)
    except Exception:
        return None

def get_target_date(msg_date, msg_text):
    text_lower = msg_text.lower()
    if 'tomorrow' in text_lower:
        return msg_date + timedelta(days=1)
    elif 'tonight' in text_lower or 'today' in text_lower:
        return msg_date
    elif 'sunday' in text_lower:
        days_ahead = 6 - msg_date.weekday()
        if days_ahead <= 0:
            days_ahead += 7
        return msg_date + timedelta(days=days_ahead)
    elif 'weekend' in text_lower:
        days_ahead = 6 - msg_date.weekday()
        if days_ahead < 0:
            days_ahead += 7
        return msg_date + timedelta(days=max(0, days_ahead))
    return msg_date + timedelta(days=1)

def stream_messages(file_path):
    line_regex = re.compile(r'^(\d{1,2})/(\d{1,2})/(\d{2}),\s*(\d{1,2}):(\d{2})\s*([\u202f\s]*(?:AM|PM|am|pm))?\s*-\s*(.*?)$')
    current_msg = None
    
    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
        for line in f:
            match = line_regex.match(line)
            if match:
                if current_msg:
                    yield current_msg
                
                date_str = f"{match.group(1)}/{match.group(2)}/{match.group(3)}"
                time_str = f"{match.group(4)}:{match.group(5)} {match.group(6).strip() if match.group(6) else ''}"
                remainder = match.group(7).strip()
                
                if ':' in remainder:
                    sender, content = remainder.split(':', 1)
                    current_msg = {
                        'date_str': date_str,
                        'time_str': time_str,
                        'sender': sender.strip(),
                        'content': content.strip()
                    }
                else:
                    current_msg = None
            else:
                if current_msg:
                    current_msg['content'] += '\n' + line.strip()
        
        if current_msg:
            yield current_msg

def analyze_chat():
    chat_file = find_chat_file()
    if not chat_file:
        print('Error: WhatsApp chat export .txt not found in root or Whatsapp_chat folder.')
        return
    
    print(f'Streaming and parsing: {chat_file}')
    
    member_data = {}
    default_members = {'Logesh (You)', 'Varshen Sambuliyandi', 'Srinath Vengatasamy', 'Shiv Natrajan'}
    for m in default_members:
        member_data[m] = {
            'total_messages': 0,
            'project_messages': 0,
            'off_topic_messages': 0,
            'last_active_date': None,
            'commitments': []
        }
    
    # Collect ALL messages for recent_chat.txt extraction
    all_messages = []
        
    for msg in stream_messages(chat_file):
        sender = SENDER_ALIASES.get(msg['sender'], msg['sender'])
        content = msg['content']
        date_str = msg['date_str']
        
        # Store for recent_chat.txt
        all_messages.append(f"[{date_str}] {sender}: {content}")
        
        msg_date = parse_date(date_str)
        if not msg_date:
            continue
            
        if sender not in member_data:
            member_data[sender] = {
                'total_messages': 0,
                'project_messages': 0,
                'off_topic_messages': 0,
                'last_active_date': None,
                'commitments': []
            }
            
        m_stats = member_data[sender]
        m_stats['total_messages'] += 1
        
        if m_stats['last_active_date'] is None or msg_date > m_stats['last_active_date']:
            m_stats['last_active_date'] = msg_date
            
        content_lower = content.lower()
        is_project = any(kw in content_lower for kw in PROJECT_KEYWORDS)
        if is_project:
            m_stats['project_messages'] += 1
        else:
            m_stats['off_topic_messages'] += 1
            
        is_completion = any(re.search(pat, content_lower) for pat in COMPLETION_PATTERNS)
        if is_completion:
            for comm in reversed(m_stats['commitments']):
                if comm['status'] == 'PENDING':
                    comm['status'] = 'COMPLETED'
                    break
        
        is_commitment = any(re.search(pat, content_lower) for pat in COMMITMENT_PATTERNS)
        if is_commitment and not (is_completion and 'will' not in content_lower and 'gonna' not in content_lower):
            target_dt = get_target_date(msg_date, content)
            m_stats['commitments'].append({
                'date': msg_date,
                'text': content.replace('\n', ' ').replace('\r', ''),
                'target_date': target_dt,
                'status': 'PENDING'
            })
            
    metrics_path = 'team_metrics.txt'
    with open(metrics_path, 'w', encoding='utf-8') as out:
        out.write('=== UNBRIYANI ACCOUNTABILITY REPORT ===\n')
        out.write(f'Generated Reference Date: {CURRENT_DATE.strftime("%Y-%m-%d")}\n')
        out.write('=======================================\n\n')
        
        for member, data in member_data.items():
            if data['total_messages'] == 0:
                out.write(f'[{member}]\n')
                out.write('- Days since last message: Never active in this log\n')
                out.write('- Total Messages: 0\n')
                out.write('- Focus: N/A\n\n')
                continue
                
            last_date = data['last_active_date']
            days_since = (CURRENT_DATE - last_date).days
            
            proj_count = data['project_messages']
            tot_count = data['total_messages']
            proj_pct = (proj_count / tot_count * 100) if tot_count > 0 else 0.0
            
            if proj_pct >= 45:
                focus = f'Hardcore Developer ({proj_pct:.1f}% Project Talk)'
            elif proj_pct >= 25:
                focus = f'Moderately Focused ({proj_pct:.1f}% Project Talk)'
            else:
                focus = f'Noise Maker / Distracted ({proj_pct:.1f}% Project Talk)'
                
            out.write(f'[{member}]\n')
            out.write(f'- Days since last message: {days_since} days ago (Last: {last_date.strftime("%Y-%m-%d")})\n')
            out.write(f'- Total Messages: {tot_count}\n')
            out.write(f'- Project-related: {proj_count} | Off-topic: {data["off_topic_messages"]}\n')
            out.write(f'- Focus Status: {focus}\n')
            
            commitments = data['commitments']
            pending = []
            missed = []
            completed = []
            
            for comm in commitments:
                if comm['status'] == 'COMPLETED':
                    completed.append(comm)
                else:
                    if comm['target_date'] < CURRENT_DATE:
                        missed.append(comm)
                    else:
                        pending.append(comm)
                        
            out.write('- Promises & Commitments:\n')
            
            if not commitments:
                out.write('  (No commitments found in log)\n')
            else:
                if missed:
                    out.write('  * MISSED/OVERDUE:\n')
                    for comm in missed:
                        out.write(f'    - [{comm["date"].strftime("%Y-%m-%d")} -> Target: {comm["target_date"].strftime("%Y-%m-%d")}]: "{comm["text"]}"\n')
                if pending:
                    out.write('  * PENDING/ACTIVE:\n')
                    for comm in pending:
                        out.write(f'    - [{comm["date"].strftime("%Y-%m-%d")} -> Target: {comm["target_date"].strftime("%Y-%m-%d")}]: "{comm["text"]}"\n')
                if completed:
                    out.write('  * COMPLETED:\n')
                    for comm in completed:
                        out.write(f'    - [{comm["date"].strftime("%Y-%m-%d")}]: "{comm["text"]}"\n')
            out.write('\n')
            
    print(f'Metrics saved to {metrics_path}')
    
    # Save the last 200 raw messages as recent_chat.txt for the bot
    recent_path = 'recent_chat.txt'
    recent_msgs = all_messages[-200:] if len(all_messages) > 200 else all_messages
    with open(recent_path, 'w', encoding='utf-8') as out:
        out.write(f'=== LAST {len(recent_msgs)} MESSAGES (raw conversation) ===\n\n')
        for line in recent_msgs:
            out.write(line.replace('\r', '') + '\n')
    print(f'Recent chat saved to {recent_path} ({len(recent_msgs)} messages)')

if __name__ == '__main__':
    analyze_chat()
