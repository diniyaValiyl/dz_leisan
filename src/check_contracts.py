from pathlib import Path
import csv
from datetime import datetime

D = Path("data")
C_DIR = D / "contracts_txt"
R_DIR = Path("reports")

CHK_FILE = D / "contract_checklist.csv"
ISS_FILE = R_DIR / "contract_issues.csv"
SUM_FILE = R_DIR / "contract_summary.txt"

def read_rules(p):
    rules = []
    try:
        with open(p, mode='r', encoding='utf-8-sig') as f:
            rdr = csv.DictReader(f)
            for row in rdr:
                rules.append({
                    'id': row.get('rule_id', '').strip(),
                    'type': row.get('rule_type', '').strip().lower(),
                    'pat': row.get('pattern', '').strip().lower(),
                    'sev': row.get('severity', '').strip(),
                    'comm': row.get('comment', '').strip()
                })
    except FileNotFoundError:
        print(f"File not found: {p}")
    return rules

def check_contract(txt, rules):
    results = []
    txt_low = txt.lower()
    
    for r in rules:
        found = r['pat'] in txt_low
        
        if r['type'] == 'required':
            status = 'FOUND' if found else 'MISSING'
        else:
            status = 'FOUND_RISK' if found else 'NOT_FOUND'
        
        results.append({
            'id': r['id'],
            'type': r['type'],
            'sev': r['sev'],
            'pat': r['pat'],
            'status': status,
            'comm': r['comm']
        })
    
    return results

def main():
    R_DIR.mkdir(parents=True, exist_ok=True)
    
    rules = read_rules(CHK_FILE)
    if not rules:
        print("No rules found")
        return
    
    files = list(C_DIR.glob("*.txt"))
    if not files:
        print(f"No txt files in {C_DIR}")
        return
    
    print(f"Contracts: {len(files)}")
    print(f"Rules: {len(rules)}")
    
    all_issues = []
    contract_summaries = []
    total_critical = 0
    
    for f in files:
        print(f"Checking: {f.name}")
        
        try:
            with open(f, 'r', encoding='utf-8') as fh:
                txt = fh.read()
            
            res = check_contract(txt, rules)
            
            contract_critical = 0
            critical_missing = []
            critical_risks = []
            
            for r in res:
                all_issues.append({
                    'contract_file': f.name,
                    'rule_id': r['id'],
                    'rule_type': r['type'],
                    'severity': r['sev'],
                    'pattern': r['pat'],
                    'status': r['status'],
                    'comment': r['comm']
                })
                
                if r['sev'] == 'Критично':
                    if r['type'] == 'required' and r['status'] == 'MISSING':
                        contract_critical += 1
                        critical_missing.append(r['id'])
                    elif r['type'] == 'risk' and r['status'] == 'FOUND_RISK':
                        contract_critical += 1
                        critical_risks.append(r['id'])
            
            total_critical += contract_critical
            
            findings = []
            if critical_missing:
                findings.append(f"missing: {', '.join(critical_missing)}")
            if critical_risks:
                findings.append(f"risks: {', '.join(critical_risks)}")
            if not findings:
                findings.append("no critical issues")
            
            contract_summaries.append({
                'name': f.name,
                'critical': contract_critical,
                'findings': findings
            })
            
        except Exception as e:
            print(f"Error: {e}")
    
    with open(ISS_FILE, mode='w', encoding='utf-8', newline='') as f:
        fields = ['contract_file', 'rule_id', 'rule_type', 'severity', 'pattern', 'status', 'comment']
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(all_issues)
    
    with open(SUM_FILE, mode='w', encoding='utf-8') as f:
        f.write(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"Contracts checked: {len(files)}\n")
        f.write(f"Total critical issues: {total_critical}\n\n")
        
        f.write("SUMMARY BY CONTRACT:\n")
        for s in contract_summaries:
            f.write(f"\n{s['name']} (critical: {s['critical']}):\n")
            for finding in s['findings']:
                f.write(f"  - {finding}\n")
    
    print(f"\nIssues report: {ISS_FILE}")
    print(f"Summary report: {SUM_FILE}")

if __name__ == '__main__':
    main()