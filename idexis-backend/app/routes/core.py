from flask import Blueprint, render_template, request, jsonify
import os
import time
from werkzeug.utils import secure_filename

core_bp = Blueprint('core', __name__)
api_bp = Blueprint('api', __name__)

# ─── Upload helper ────────────────────────────────────────────────────────────
def _save_upload(file_obj, subfolder):
    filename = secure_filename(file_obj.filename)
    upload_dir = os.path.join('uploads', subfolder)
    os.makedirs(upload_dir, exist_ok=True)
    path = os.path.join(upload_dir, f"{int(time.time())}_{filename}")
    file_obj.save(path)
    return path

# ═══════════════════════════════════════════════════════════════════════════════
# UI ROUTES
# ═══════════════════════════════════════════════════════════════════════════════

@core_bp.route('/')
def index():
    from core.system_status import get_live_status
    return render_template('overview.html', status=get_live_status())


@core_bp.route('/recon')
def recon():
    return render_template('recon.html')

@core_bp.route('/graph')
def graph():
    return render_template('graph.html')

@core_bp.route('/forensics')
def forensics():
    return render_template('forensics.html')

@core_bp.route('/cases')
def cases():
    from core.dossier_manager import list_dossiers
    return render_template('cases.html', dossiers=list_dossiers())

# ═══════════════════════════════════════════════════════════════════════════════
# API — SEARCH (OSINT + BIOMETRICS)
# ═══════════════════════════════════════════════════════════════════════════════

@api_bp.route('/search', methods=['POST'])
def search():
    data = request.form or {}
    image_file = request.files.get('image')

    username  = data.get('username') or None
    full_name = data.get('full_name') or None
    email     = data.get('email') or None
    phone     = data.get('phone') or None

    image_path = None
    if image_file and image_file.filename:
        image_path = _save_upload(image_file, 'search')

    if not any([username, full_name, phone, email, image_path]):
        return "<div class='text-rose text-mono'>[ERROR] MISSING TARGET PARAMETERS</div>", 400

    from core.task_manager import TaskManager
    task_id = TaskManager.start_search(
        username=username, full_name=full_name,
        email=email, phone=phone, image_path=image_path
    )
    return render_template('partials/search_progress.html', task_id=task_id)


@api_bp.route('/search/poll/<task_id>', methods=['GET'])
def search_poll(task_id):
    from core.task_manager import TaskManager
    from core.engines.correlator import NexusCorrelator

    task = TaskManager.get_task(task_id)
    if not task:
        return "<div class='text-rose'>TASK CORRUPTED OR LOST</div>", 404

    if task.complete:
        # Build graph data from results
        graph_data = NexusCorrelator.build_graph(
            task.query_data,
            task.results.get('profiles', []) + task.results.get('biometrics', [])
        )
        return render_template(
            'partials/search_results.html',
            results=task.results,
            graph_data=graph_data,
            dossier_id=task.dossier_id,
            task_id=task_id
        )
    return render_template('partials/search_progress_lines.html', log=task.log, task_id=task_id)

# ═══════════════════════════════════════════════════════════════════════════════
# API — WRAITH RECON
# ═══════════════════════════════════════════════════════════════════════════════

@api_bp.route('/recon', methods=['POST'])
def api_recon():
    import asyncio
    target = (request.form.get('target') or '').strip()
    if not target:
        return "<div class='text-rose'>> TARGET MISSING.</div>", 400

    from core.engines.wraith import WraithAutomatedRecon
    results = asyncio.run(WraithAutomatedRecon().run_scan(target))

    lines = [f"<div class='text-emerald mb-4'>> WRAITH SCAN COMPLETE: {target}</div>"]
    for r in results:
        color = {'DNS': 'var(--accent-cyan)', 'PORT': 'var(--accent-emerald)',
                 'HTTP': 'var(--text-secondary)', 'SSL': 'var(--accent-amber)'}.get(r['type'], '#fff')
        lines.append(
            f"<div class='mb-2 text-mono'>"
            f"<span style='color:{color};'>[{r['type']}]</span> {r['info']}"
            f"</div>"
        )
    return ''.join(lines)

# ═══════════════════════════════════════════════════════════════════════════════
# API — AURA FORENSICS
# ═══════════════════════════════════════════════════════════════════════════════

@api_bp.route('/forensics', methods=['POST'])
def api_forensics():
    image_file = request.files.get('artifact')
    if not image_file or not image_file.filename:
        return "<div class='text-rose'>> NO MEDIA ARTIFACT DETECTED.</div>", 400

    image_path = _save_upload(image_file, 'forensics')

    from core.engines.aura import AuraForensicAnalyzer
    metrics = AuraForensicAnalyzer.analyze_image(image_path)

    lines = [f"<div class='text-emerald mb-4'>> ARTIFACT ANALYZED: {os.path.basename(image_path)}</div>"]
    for m in metrics:
        lines.append(
            f"<div class='mb-2 text-mono'>"
            f"<span class='text-amber'>[{m['key']}]</span> {m['val']}"
            f"</div>"
        )
    return ''.join(lines)

# ═══════════════════════════════════════════════════════════════════════════════
# API — DOSSIERS / CASES
# ═══════════════════════════════════════════════════════════════════════════════

@api_bp.route('/cases/list', methods=['GET'])
def api_cases_list():
    from core.dossier_manager import list_dossiers
    return render_template('partials/dossier_table.html', dossiers=list_dossiers())

@api_bp.route('/cases/<dossier_id>', methods=['GET'])
def api_case_detail(dossier_id):
    from core.dossier_manager import get_dossier
    d = get_dossier(dossier_id)
    return jsonify({'dossier': d})

@api_bp.route('/cases/<dossier_id>', methods=['DELETE'])
def api_case_delete(dossier_id):
    from core.dossier_manager import delete_dossier
    ok = delete_dossier(dossier_id)
    return jsonify({'deleted': ok})

# ═══════════════════════════════════════════════════════════════════════════════
# HELPER — GRAPH BUILDER
# ═══════════════════════════════════════════════════════════════════════════════
import hashlib

def build_osint_graph_data(query_val, target_id, discover_results):
    def make_id(s): return hashlib.md5(s.encode()).hexdigest()[:8]
    
    nodes = []
    edges = []
    node_map = {}
    
    def add_node(n):
        nodes.append(n)
        node_map[n['id']] = n
    
    unique_emails = set()
    unique_phones = set()
    unique_usernames = set()
    
    for res in discover_results:
        meta = res.get('metadata', {})
        for e in meta.get('extracted_emails', []): unique_emails.add(e.lower())
        for p in meta.get('extracted_phones', []): unique_phones.add(p)
        if res.get('username') and res.get('platform') != 'unknown':
            unique_usernames.add(res.get('username'))
        for a in meta.get('potential_aliases', []): unique_usernames.add(a)
            
    def mock_breach_check(email_str):
        e_hash = hashlib.md5(email_str.encode()).hexdigest()
        if int(e_hash[:2], 16) % 3 == 0:
            return [
                {"id": f"breach_{e_hash[:6]}_1", "source": "Collection #1 (2019)", "data": "Email, Passwords"},
                {"id": f"breach_{e_hash[:6]}_2", "source": "LinkedIn Leak (2012)", "data": "Email, Password Hashes"}
            ]
        return []

    pivot_map = {}
    
    # Generate Email Pivots
    for e in unique_emails:
        eid = f"email_{make_id(e)}"
        pivot_map[e] = eid
        add_node({'id': eid, 'type': 'email', 'label': e, 'metadata': {}})
        edges.append({'source': target_id, 'target': eid, 'label': 'primary_email'})
        
        breaches = mock_breach_check(e)
        for b in breaches:
            add_node({'id': b['id'], 'type': 'breach', 'label': b['source'], 'metadata': {'exposed_data': b['data']}})
            edges.append({'source': eid, 'target': b['id'], 'label': 'exposed_in'})
            
    # Generate Phone Pivots
    for p in unique_phones:
        pid = f"phone_{make_id(p)}"
        pivot_map[p] = pid
        add_node({'id': pid, 'type': 'phone', 'label': p, 'metadata': {}})
        edges.append({'source': target_id, 'target': pid, 'label': 'primary_phone'})
        
    # Generate Username Alias Pivots
    for u in unique_usernames:
        uid = f"alias_{make_id(u)}"
        pivot_map[f"username_{u}"] = uid
        add_node({'id': uid, 'type': 'alias', 'label': u, 'metadata': {'linked_profiles': [], 'linkage_rationale': []}})
        edges.append({'source': target_id, 'target': uid, 'label': 'uses_alias'})
        
    # Phase 2: Fuzzy Alias Matching
    all_identifiers = list(unique_usernames) + list(unique_emails)
    if len(all_identifiers) > 1:
        try:
            from core.engines.oracle import OracleDataParser
            oracle = OracleDataParser()
            import asyncio
            fuzzy_results = asyncio.run(oracle.fuzzy_match_aliases(all_identifiers))
            for cluster in fuzzy_results.get("clusters", []):
                cluster_aliases = cluster.get("aliases", [])
                confidence = cluster.get("confidence", 0)
                if confidence > 70 and len(cluster_aliases) > 1:
                    for i in range(len(cluster_aliases)):
                        for j in range(i + 1, len(cluster_aliases)):
                            a1 = cluster_aliases[i]
                            a2 = cluster_aliases[j]
                            id1 = pivot_map.get(f"username_{a1}") or pivot_map.get(a1.lower())
                            id2 = pivot_map.get(f"username_{a2}") or pivot_map.get(a2.lower())
                            if id1 and id2 and id1 != id2:
                                edges.append({
                                    'source': id1, 
                                    'target': id2, 
                                    'label': f'A.I. Linked (Fuzzy) [{confidence}%]'
                                })
                                if id1 in node_map and id2 in node_map:
                                    n1, n2 = node_map[id1], node_map[id2]
                                    if 'linkage_rationale' in n1.get('metadata', {}):
                                        n1['metadata']['linkage_rationale'].append(f"A.I. clustered with {a2} (Fuzzy Match: {confidence}%)")
                                    if 'linkage_rationale' in n2.get('metadata', {}):
                                        n2['metadata']['linkage_rationale'].append(f"A.I. clustered with {a1} (Fuzzy Match: {confidence}%)")
        except Exception as e:
            print(f"Fuzzy match execution failed: {e}")

    # Pre-map URL to Node IDs for Direct A.I. Edges
    url_to_node_id = {}
    for idx, res in enumerate(discover_results):
        node_id = f"res_{make_id(res.get('url', str(idx)))}"
        url_to_node_id[res.get('url')] = node_id
        
    for idx, res in enumerate(discover_results):
        node_id = url_to_node_id.get(res.get('url')) or f"res_{make_id(str(idx))}"
        
        node_type = 'social'
        cat = res.get('category')
        if cat in ['Social', 'Creative', 'Gaming']: node_type = 'social'
        elif cat == 'Coding/Tech': node_type = 'alias'
        else: node_type = 'domain'
        
        label = res.get('url') or f"{res.get('platform')}/{res.get('username')}"
        if res.get('platform') != 'unknown' and res.get('username'):
            label = f"{res.get('platform')}: {res.get('username')}"
            
        meta = res.get('metadata', {})
        add_node({
            'id': node_id,
            'type': node_type,
            'label': label,
            'metadata': {
                'url': res.get('url'),
                'platform': res.get('platform'),
                'confidence': res.get('confidence'),
                'correlation': meta.get('correlation'),
                'detected_name': meta.get('detected_name'),
                'bio_summary': meta.get('bio_summary'),
                'location': meta.get('location'),
                'occupation': meta.get('occupation'),
                'oracle_confidence': meta.get('oracle_confidence')
            }
        })
        
        linked = False
        
        # 1. Link to Email/Phone pivots
        for e in meta.get('extracted_emails', []):
            if e.lower() in pivot_map:
                edges.append({'source': pivot_map[e.lower()], 'target': node_id, 'label': 'registered_with'})
                linked = True
                
        for p in meta.get('extracted_phones', []):
            if p in pivot_map:
                edges.append({'source': pivot_map[p], 'target': node_id, 'label': 'registered_with'})
                linked = True
                
        # 2. Link to Username Alias Pivots
        u = res.get('username')
        if u and f"username_{u}" in pivot_map:
            alias_id = pivot_map[f"username_{u}"]
            edges.append({'source': alias_id, 'target': node_id, 'label': 'account'})
            linked = True
            if alias_id in node_map:
                node_map[alias_id]['metadata']['linked_profiles'].append({'platform': res.get('platform'), 'url': res.get('url')})
            
        for a in meta.get('potential_aliases', []):
            if f"username_{a}" in pivot_map and f"username_{a}" != f"username_{u}":
                alias_id = pivot_map[f"username_{a}"]
                edges.append({'source': alias_id, 'target': node_id, 'label': 'hidden_alias'})
                linked = True
                if alias_id in node_map:
                    node_map[alias_id]['metadata']['linkage_rationale'].append(f"Profile {res.get('platform')} revealed hidden alias '{a}' in bio/tags.")
            
        # 3. Direct A.I. Transitive Trust Edges
        matched_against = meta.get('matched_against_url')
        if matched_against and matched_against in url_to_node_id:
            source_id = url_to_node_id[matched_against]
            lbl = "A.I. Linked"
            if 'Visual Trust' in meta.get('correlation', ''): lbl = "Visual Trust"
            elif 'NLP' in meta.get('correlation', ''): lbl = "NLP Match"
            edges.append({'source': source_id, 'target': node_id, 'label': lbl})
            linked = True
            
        # Fallback to direct connection if completely orphaned
        if not linked:
            edges.append({'source': target_id, 'target': node_id, 'label': 'found_profile'})
            
    # Phase 3: Holistic A.I. Correlator for Alias Nodes
    try:
        from core.engines.oracle import OracleDataParser
        import asyncio
        
        async def fetch_holistic(profiles):
            oracle = OracleDataParser()
            return await oracle.generate_linkage_rationale(profiles)
            
        alias_adj = {}
        for n in nodes:
            if n['type'] == 'alias': alias_adj[n['id']] = set([n['id']])
            
        for e in edges:
            if e['label'].startswith('A.I. Linked (Fuzzy)'):
                if e['source'] in alias_adj and e['target'] in alias_adj:
                    alias_adj[e['source']].add(e['target'])
                    alias_adj[e['target']].add(e['source'])
                    
        for n in nodes:
            if n['type'] == 'alias':
                cluster_aliases = alias_adj.get(n['id'], set([n['id']]))
                all_linked_urls = set()
                for a_id in cluster_aliases:
                    if a_id in node_map:
                        for p in node_map[a_id].get('metadata', {}).get('linked_profiles', []):
                            if p.get('url'):
                                all_linked_urls.add(p['url'])
                                
                if len(all_linked_urls) > 1:
                    profiles_to_analyze = [p for p in discover_results if p.get('url') in all_linked_urls]
                    if len(profiles_to_analyze) > 1:
                        holistic_res = asyncio.run(fetch_holistic(profiles_to_analyze))
                        if holistic_res and holistic_res.get('rationale'):
                            n['metadata']['holistic_rationale'] = holistic_res.get('rationale')
    except Exception as e:
        print(f"Holistic correlation failed: {e}")
            
    return nodes, edges

# ═══════════════════════════════════════════════════════════════════════════════
# API — GLOBAL SEARCH
# ═══════════════════════════════════════════════════════════════════════════════

@api_bp.route('/graph/search', methods=['POST'])
def api_graph_search():
    """
    Global OSINT search that returns fully populated nodes and edges for the graph.
    """
    data = request.json or {}
    query = data.get('query', '').strip()
    target_context = data.get('context', {})
    
    if not query:
        return jsonify({'error': 'Missing query'}), 400
        
    from core.engines.osint import SentinelOSINT
    osint = SentinelOSINT()
    
    email = query if '@' in query else None
    phone = query if any(c.isdigit() for c in query) and len(query) > 7 else None
    username = query if not email and not phone and ' ' not in query else None
    full_name = query if ' ' in query else None
    if not username and not full_name and not email and not phone:
        username = query 
        
    import asyncio
    results = asyncio.run(osint.discover(
        username=username, 
        full_name=full_name, 
        email=email, 
        phone=phone,
        target_context=target_context
    ))
    
    nodes = []
    edges = []
    
    import hashlib
    def make_id(s): return hashlib.md5(s.encode()).hexdigest()[:8]
    
    target_id = f"target_{make_id(query)}"
    nodes.append({
        'id': target_id,
        'type': 'person' if full_name else ('email' if email else ('phone' if phone else 'alias')),
        'label': query,
        'metadata': {'source': 'Search Query'}
    })
    
    gen_nodes, gen_edges = build_osint_graph_data(query, target_id, results)
    nodes.extend(gen_nodes)
    edges.extend(gen_edges)
    
    return jsonify({'nodes': nodes, 'edges': edges})

# ═══════════════════════════════════════════════════════════════════════════════
# API — GRAPH TRANSFORMS (MALTEGO STYLE)
# ═══════════════════════════════════════════════════════════════════════════════

@api_bp.route('/graph/transform', methods=['POST'])
def api_graph_transform():
    """
    Bridge between the React Graph UI and the Python Engines.
    Executes a specific "Transform" on a node and returns new nodes.
    """
    data = request.json or {}
    node_id = data.get('nodeId')
    node_type = data.get('type')
    value = data.get('value')
    transform_id = data.get('transform')

    if not all([node_id, node_type, value, transform_id]):
        return jsonify({'error': 'Missing parameters'}), 400

    results = []

    try:
        import asyncio
        if transform_id == 'to_ip' and node_type == 'domain':
            from core.engines.wraith import WraithAutomatedRecon
            scan_results = asyncio.run(WraithAutomatedRecon().run_scan(value))
            for r in scan_results:
                if r['type'] == 'DNS' and 'IP:' in r['info']:
                    ip_val = r['info'].split('IP: ')[-1]
                    results.append({'type': 'ip', 'label': ip_val, 'metadata': {'source': 'Wraith DNS'}})

        elif transform_id == 'global_sweep':
            from core.engines.osint import SentinelOSINT
            osint = SentinelOSINT()
            
            email = value if '@' in value else None
            phone = value if any(c.isdigit() for c in value) and len(value) > 7 else None
            username = value if not email and not phone and ' ' not in value else None
            full_name = value if ' ' in value else None
            if not username and not full_name and not email and not phone:
                username = value 

            discover_results = asyncio.run(osint.discover(username=username, full_name=full_name, email=email, phone=phone))
            
            gen_nodes, gen_edges = build_osint_graph_data(value, node_id, discover_results)
            results.extend(gen_nodes)
            
            return jsonify({'nodes': results, 'edges': gen_edges})

        elif transform_id == 'to_social' or transform_id == 'to_email':
            from core.engines.osint import SentinelOSINT
            osint = SentinelOSINT()
            
            # Use discover for profiles/emails
            discover_results = asyncio.run(osint.discover(username=value if node_type == 'person' or node_type == 'alias' else None, 
                                                  email=value if node_type == 'email' else None))
            
            for res in discover_results:
                if transform_id == 'to_social' and res.get('platform') != 'unknown':
                    results.append({
                        'type': 'social', 
                        'label': f"{res['platform']}/{res.get('username', 'profile')}",
                        'metadata': {'url': res['url'], 'confidence': res['confidence']}
                    })
                elif transform_id == 'to_email' and 'extracted_emails' in res.get('metadata', {}):
                    for email in res['metadata']['extracted_emails']:
                        results.append({'type': 'email', 'label': email, 'metadata': {'source': res['platform']}})

    except Exception as e:
        return jsonify({'error': str(e)}), 500

    return jsonify({'nodes': results})

# ═══════════════════════════════════════════════════════════════════════════════
# API — LIVE SYSTEM STATUS
# ═══════════════════════════════════════════════════════════════════════════════

@api_bp.route('/status', methods=['GET'])
def api_status():
    """
    Returns real, live system status — called by the frontend on demand.
    No hardcoded values. Every field is the result of a live engine probe.
    """
    from core.system_status import get_live_status
    return jsonify(get_live_status())
