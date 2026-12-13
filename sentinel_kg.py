import networkx as nx
from pyvis.network import Network
import os

class SentinelKG:
    def __init__(self, output_path="logs/sentinel_graph.html"):
        self.output_path = output_path
        self.graph = nx.DiGraph()
        os.makedirs(os.path.dirname(self.output_path), exist_ok=True)
        self._initialize_base_nodes()

    def _initialize_base_nodes(self):
        """Seed the graph with basic nodes for the presentation."""
        self.graph.add_node("Sentinel-Node Agent", color="#3b82f6", size=32, label="Sentinel-Node Agent")
        self.graph.add_node("Server Farm", color="#10b981", size=28, label="Server Farm")
        self.graph.add_edge("Sentinel-Node Agent", "Server Farm", label="Monitoring")

    def add_incident(self, log_id, log_content, issue_type, fix_applied):
        """Adds a new incident trace to the Knowledge Graph."""
        log_label = f"Log: {log_id}"
        self.graph.add_node(log_label, color="#f59e0b", size=20, label=log_label, title=log_content)
        self.graph.add_edge("Server Farm", log_label, label="Emitted")

        issue_label = f"Issue: {issue_type}"
        self.graph.add_node(issue_label, color="#ef4444", size=24, label=issue_label)
        self.graph.add_edge(log_label, issue_label, label="Classified As")

        fix_label = f"Fix: {fix_applied}"
        self.graph.add_node(fix_label, color="#06b6d4", size=22, label=fix_label)
        self.graph.add_edge(issue_label, fix_label, label="Triggered")
        
        self.save_visualization()

    def save_visualization(self):
        """Generates an interactive full-screen HTML graph for the user to view."""
        net = Network(height="100vh", width="100%", bgcolor="#111827", font_color="#f3f4f6", directed=True)
        net.from_nx(self.graph)
        
        options = """{
            "nodes": {
                "font": {
                    "size": 14,
                    "color": "#ffffff",
                    "strokeWidth": 2,
                    "strokeColor": "#000000"
                }
            },
            "edges": {
                "font": {
                    "size": 11,
                    "color": "#9ca3af",
                    "strokeWidth": 2,
                    "strokeColor": "#111827"
                },
                "arrows": {"to": {"enabled": true, "scaleFactor": 1}},
                "smooth": {"type": "continuous"}
            },
            "physics": {
                "barnesHut": {
                    "gravitationalConstant": -6000,
                    "centralGravity": 0.25,
                    "springLength": 160,
                    "springConstant": 0.04,
                    "damping": 0.09
                },
                "minVelocity": 0.75
            },
            "interaction": {
                "hover": true,
                "navigationButtons": true,
                "keyboard": true
            }
        }"""
        net.set_options(options)
        
        try:
            net.save_graph(self.output_path)
            with open(self.output_path, 'r', encoding='utf-8') as f:
                html = f.read()
                
            custom_style = """
            <style>
                html, body {
                    margin: 0 !important;
                    padding: 0 !important;
                    width: 100% !important;
                    height: 100% !important;
                    overflow: hidden !important;
                    background-color: #111827 !important;
                }
                #mynetwork {
                    width: 100vw !important;
                    height: 100vh !important;
                    border: none !important;
                    position: absolute !important;
                    top: 0 !important;
                    left: 0 !important;
                    background-color: #111827 !important;
                }
            </style>
            """
            html = html.replace('lib/bindings/utils.js', 'https://cdnjs.cloudflare.com/ajax/libs/vis-network/9.1.2/dist/vis-network.min.js')
            html = html.replace('</head>', custom_style + '</head>')
            
            with open(self.output_path, 'w', encoding='utf-8') as f:
                f.write(html)
                
            print(f"[*] Knowledge Graph updated: {self.output_path}")
        except Exception as e:
            print(f"[!] Error saving graph: {e}")

if __name__ == "__main__":
    import sys
    target = sys.argv[1] if len(sys.argv) > 1 else "/home/piran/sentinel-node/logs/sentinel_graph.html"
    kg = SentinelKG(target)
    kg.add_incident("194022", "Disk partition /home/piran is 99% full", "Disk Failure", "Cleared /tmp & expanded volume")
    kg.add_incident("194026", "Unauthorized sudo execution detected", "Security Breach", "Restricted user & notified admin")
    print("Graph generated successfully at", target)
