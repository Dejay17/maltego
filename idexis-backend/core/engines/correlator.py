class NexusCorrelator:
    """
    Nexus Entity Graph Visualizer Logic.
    Takes flat search outputs and builds a Node/Edge JSON graph for visualization in D3/Vis.js.
    """
    
    @staticmethod
    def build_graph(target_params: dict, osint_results: list):
        nodes = []
        edges = []
        
        # Root Node
        root_id = "target_root"
        label = target_params.get("username") or target_params.get("full_name") or "TARGET"
        nodes.append({"id": root_id, "label": label, "group": "root"})
        
        # Correlate OSINT results
        platforms_seen = set()
        
        for res in osint_results:
            platform = res.get("platform", "web")
            if platform not in platforms_seen:
                platforms_seen.add(platform)
                nodes.append({"id": platform, "label": platform.upper(), "group": "platform"})
                edges.append({"from": root_id, "to": platform})
                
            match_id = f"match_{res.get('username')}_{platform}"
            nodes.append({"id": match_id, "label": str(res.get("username")), "group": "hit"})
            edges.append({"from": platform, "to": match_id})
            
        return {"nodes": nodes, "edges": edges}
