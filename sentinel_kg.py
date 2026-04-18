import networkx as nx
from pyvis.network import Network
import os

class SentinelKG:
    def __init__(self, output_path="logs/sentinel_graph.html"):
        self.output_path = output_path
        self.graph = nx.DiGraph()
        # Ensure the directory for the output path exists
        os.makedirs(os.path.dirname(self.output_path), exist_ok=True)
        self._initialize_base_nodes()

    def _initialize_base_nodes(self):
        """Seed the graph with basic nodes for the presentation."""
        self.graph.add_node("Sentinel-Node Agent", color="blue", size=30, label="Sentinel-Node Agent")
        self.graph.add_node("Server Farm", color="green", size=25, label="Server Farm")
        self.graph.add_edge("Sentinel-Node Agent", "Server Farm", label="Monitoring")

    def add_incident(self, log_id, log_content, issue_type, fix_applied):
        """Adds a new incident trace to the Knowledge Graph."""
        
        # 1. Log Info Node
        log_label = f"Log: {log_id}"
        self.graph.add_node(log_label, color="orange", label=log_label)
        self.graph.add_edge("Server Farm", log_label, label="Emitted")

        # 2. Issue Type Node (The 'What')
        issue_label = f"Issue: {issue_type}"
        self.graph.add_node(issue_label, color="red", label=issue_label)
        self.graph.add_edge(log_label, issue_label, label="Classified As")

        # 3. Remediation Node (The 'How')
        fix_label = f"Fix: {fix_applied}"
        self.graph.add_node(fix_label, color="cyan", label=fix_label)
        self.graph.add_edge(issue_label, fix_label, label="Triggered")
        
        # Save the updated graph
        self.save_visualization()

    def save_visualization(self):
        """Generates an interactive HTML graph for the user to view."""
        net = Network(height="600px", width="100%", bgcolor="#222222", font_color="white", directed=True)
        net.from_nx(self.graph)
        net.toggle_physics(True)
        try:
            # We use notebook=False and cdn_resources='remote' to avoid 404 errors 
            # for local JS libraries when serving via FastAPI.
            net.save_graph(self.output_path)
            
            # Patching the generated HTML to use CDN for the libraries
            with open(self.output_path, 'r') as f:
                html = f.read()
            html = html.replace('lib/bindings/utils.js', 'https://cdnjs.cloudflare.com/ajax/libs/vis-network/9.1.2/dist/vis-network.min.js')
            with open(self.output_path, 'w') as f:
                f.write(html)
                
            print(f"[*] Knowledge Graph updated: {self.output_path}")
        except Exception as e:
            print(f"[!] Error saving graph: {e}")

if __name__ == "__main__":
    # Test simulation
    kg = SentinelKG("logs/graph_test.html")
    kg.add_incident("001", "Disk partition full", "Disk Failure", "Cleared /tmp")
    kg.add_incident("002", "Unauthorised access", "Security Breach", "Restricted user access")
    print("Test graph generated at logs/graph_test.html")
