"""
Test Script - Demonstrates the SVG Parser functionality without Streamlit
Useful for debugging and understanding how the modules work
"""

import sys
from pathlib import Path

try:
    import svg_parser
    import line_follower
    print("✓ Modules imported successfully")
except ImportError as e:
    print(f"❌ Error importing modules: {e}")
    print("\nPlease install dependencies first:")
    print("  pip install -r requirements.txt")
    sys.exit(1)


def test_node_classification():
    """Test the node classification logic."""
    print("\n" + "="*60)
    print("Testing Node Classification")
    print("="*60)
    
    test_cases = [
        ("CmmRtm_Signal1", "output"),
        ("CmmUsrIf_Output", "output"),
        ("CmmMod_Input1", "input"),
        ("CmmSig_Input2", "input"),
        ("my_signal_name", "input"),
        ("camelCaseSignal", "input"),
        ("AND", "intermediate"),
        ("OR", "intermediate"),
        ("Switch", "intermediate"),
        ("DC", "intermediate"),
        ("123", "intermediate"),
        ("True", "intermediate"),
        ("False", "intermediate"),
    ]
    
    passed = 0
    failed = 0
    
    for name, expected_type in test_cases:
        result = svg_parser._classify_node_type(name)
        status = "✓" if result == expected_type else "✗"
        
        if result == expected_type:
            passed += 1
        else:
            failed += 1
        
        print(f"{status} '{name}' -> {result} (expected: {expected_type})")
    
    print(f"\nResults: {passed} passed, {failed} failed")
    return failed == 0


def test_svg_parsing(svg_path):
    """Test SVG parsing functionality."""
    print("\n" + "="*60)
    print(f"Testing SVG Parsing: {svg_path}")
    print("="*60)
    
    if not Path(svg_path).exists():
        print(f"❌ File not found: {svg_path}")
        return False
    
    try:
        # Parse the SVG
        all_nodes, all_lines = svg_parser.parse_svg(svg_path)
        
        print(f"\n✓ Successfully parsed SVG")
        print(f"  - Nodes found: {len(all_nodes)}")
        print(f"  - Lines found: {len(all_lines)}")
        
        # Count node types
        node_types = {}
        for node in all_nodes:
            node_type = node['type']
            node_types[node_type] = node_types.get(node_type, 0) + 1
        
        print(f"\nNode Distribution:")
        for node_type, count in sorted(node_types.items()):
            print(f"  - {node_type}: {count}")
        
        # Show sample nodes
        if all_nodes:
            print(f"\nSample Nodes (first 5):")
            for node in all_nodes[:5]:
                print(f"  - {node['name']} ({node['type']}) at ({node['x']:.1f}, {node['y']:.1f})")
        
        # Show sample lines
        if all_lines:
            print(f"\nSample Lines (first 5):")
            for line in all_lines[:5]:
                start = line['start']
                end = line['end']
                print(f"  - ({start[0]:.1f}, {start[1]:.1f}) -> ({end[0]:.1f}, {end[1]:.1f})")
        
        return all_nodes, all_lines
        
    except Exception as e:
        print(f"❌ Error parsing SVG: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_connection_finding(all_nodes, all_lines, threshold=50):
    """Test connection finding."""
    print("\n" + "="*60)
    print(f"Testing Connection Finding (threshold: {threshold}px)")
    print("="*60)
    
    try:
        connections = svg_parser.connect_nodes_to_lines(all_nodes, all_lines, threshold)
        
        print(f"\n✓ Found {len(connections)} connections")
        
        if connections:
            print(f"\nSample Connections (first 10):")
            for conn in connections[:10]:
                print(f"  - {conn['from']} -> {conn['to']}")
        
        return connections
        
    except Exception as e:
        print(f"❌ Error finding connections: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_graph_building(all_nodes, connections):
    """Test graph building and path tracing."""
    print("\n" + "="*60)
    print("Testing Graph Building and Path Tracing")
    print("="*60)
    
    try:
        # Build graph
        G = line_follower.build_graph(all_nodes, connections)
        print(f"\n✓ Built graph with {G.number_of_nodes()} nodes and {G.number_of_edges()} edges")
        
        # Get statistics
        stats = line_follower.get_graph_statistics(G)
        print(f"\nGraph Statistics:")
        for key, value in stats.items():
            print(f"  - {key}: {value}")
        
        # Trace paths
        print(f"\nTracing paths from inputs to outputs...")
        mappings = line_follower.trace_paths(G)
        
        print(f"\n✓ Found {len(mappings)} Input → Output mappings")
        
        if mappings:
            print(f"\nAll Mappings:")
            for i, mapping in enumerate(mappings, 1):
                path_str = " → ".join(mapping.get('Path', [mapping['Input'], mapping['Output']]))
                print(f"  {i}. {mapping['Input']} → {mapping['Output']}")
                print(f"     Path: {path_str}")
        
        return G, mappings
        
    except Exception as e:
        print(f"❌ Error building graph or tracing paths: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Main test function."""
    print("\n" + "="*60)
    print("SVG Simulink Logic Tracer - Test Script")
    print("="*60)
    
    # Test 1: Node Classification
    test_node_classification()
    
    # Test 2-5: SVG Processing (if file is provided)
    if len(sys.argv) > 1:
        svg_path = sys.argv[1]
        
        # Parse SVG
        result = test_svg_parsing(svg_path)
        if not result:
            return
        
        all_nodes, all_lines = result
        
        # Find connections
        connections = test_connection_finding(all_nodes, all_lines)
        if not connections:
            return
        
        # Build graph and trace paths
        result = test_graph_building(all_nodes, connections)
        if not result:
            return
        
        G, mappings = result
        
        # Summary
        print("\n" + "="*60)
        print("Test Summary")
        print("="*60)
        print(f"✓ Successfully processed SVG file")
        print(f"  - Nodes: {len(all_nodes)}")
        print(f"  - Connections: {len(connections)}")
        print(f"  - Mappings: {len(mappings)}")
        print("\nTo visualize results, run the Streamlit app:")
        print("  streamlit run app.py")
        
    else:
        print("\n" + "="*60)
        print("Usage")
        print("="*60)
        print("To test with an SVG file:")
        print(f"  python {sys.argv[0]} path/to/your/file.svg")
        print("\nTo run the full application:")
        print("  streamlit run app.py")


if __name__ == "__main__":
    main()
