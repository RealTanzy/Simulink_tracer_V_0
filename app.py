"""
Streamlit Application - Main Interface
SVG Simulink Logic Tracer with Geometric "Line Follower" Robot
"""

import streamlit as st
import pandas as pd
from io import BytesIO
import tempfile
import os

# Import our modules
import svg_parser
import line_follower
import visualizer


def create_excel_export(mappings, nodes, connections, graph_stats):
    """
    Create an Excel file with multiple sheets containing all the analysis data.
    
    Args:
        mappings: List of Input->Output mappings
        nodes: List of all nodes
        connections: List of all connections
        graph_stats: Dictionary of graph statistics
        
    Returns:
        BytesIO object containing the Excel file
    """
    output = BytesIO()
    
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        # Sheet 1: Mappings (Output -> Input) - Most important!
        if mappings:
            mappings_df = pd.DataFrame([
                {'Output': m['Output'], 'Input': m['Input']}
                for m in mappings
            ])
            mappings_df.to_excel(writer, sheet_name='Mappings', index=False)
        else:
            # Create empty sheet with headers
            pd.DataFrame(columns=['Output', 'Input']).to_excel(
                writer, sheet_name='Mappings', index=False
            )
        
        # Sheet 2: Detailed Paths
        if mappings and any('Path' in m for m in mappings):
            paths_df = pd.DataFrame([
                {
                    'Input': m['Input'],
                    'Output': m['Output'],
                    'Path': ' -> '.join(m.get('Path', [])),
                    'Path Length': len(m.get('Path', []))
                }
                for m in mappings
            ])
            paths_df.to_excel(writer, sheet_name='Detailed Paths', index=False)
        
        # Sheet 3: All Nodes
        if nodes:
            nodes_df = pd.DataFrame(nodes)
            nodes_df.to_excel(writer, sheet_name='All Nodes', index=False)
        
        # Sheet 4: All Connections
        if connections:
            connections_df = pd.DataFrame(connections)
            connections_df.to_excel(writer, sheet_name='All Connections', index=False)
        
        # Sheet 5: Statistics
        stats_data = [
            {'Metric': key, 'Value': value}
            for key, value in graph_stats.items()
        ]
        stats_df = pd.DataFrame(stats_data)
        stats_df.to_excel(writer, sheet_name='Statistics', index=False)
    
    output.seek(0)
    return output


def main():
    """Main Streamlit application."""
    
    # Page configuration
    st.set_page_config(
        page_title="SVG Simulink Logic Tracer",
        page_icon="🤖",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    # Title and description
    st.title("🤖 SVG Simulink Logic Tracer")
    st.markdown("""
    **Robot Line Follower for Simulink Signal Flow Analysis**
    
    This application parses Simulink-generated SVG files and traces complete signal flow 
    from Start Nodes (Inputs) to End Nodes (Outputs), treating all intermediate logic blocks 
    as pass-through connections.
    """)
    
    # Sidebar configuration
    st.sidebar.header("⚙️ Configuration")
    
    connection_threshold = st.sidebar.slider(
        "Connection Threshold (pixels)",
        min_value=10,
        max_value=200,
        value=50,
        step=10,
        help="Maximum distance in pixels to consider a line connected to a node"
    )
    
    use_alternative_algorithm = st.sidebar.checkbox(
        "Use Alternative Path Finding",
        value=False,
        help="Use NetworkX's all_simple_paths instead of BFS (slower but more thorough)"
    )
    
    show_debug_info = st.sidebar.checkbox(
        "Show Debug Information",
        value=True,
        help="Display detailed debug information and intermediate results"
    )
    
    # File uploader
    st.header("📁 Upload SVG File")
    uploaded_file = st.file_uploader(
        "Choose a Simulink-generated SVG file",
        type=['svg'],
        help="Upload an SVG file exported from Simulink"
    )
    
    if uploaded_file is not None:
        # Save uploaded file to temporary location
        with tempfile.NamedTemporaryFile(delete=False, suffix='.svg') as tmp_file:
            tmp_file.write(uploaded_file.getvalue())
            tmp_file_path = tmp_file.name
        
        try:
            # Processing indicator
            with st.spinner("🔍 The robot is analyzing the SVG file..."):
                
                # Step 1: Parse SVG (The "Eyes")
                st.subheader("👁️ Step 1: Vision System (Parsing SVG)")
                all_nodes, all_lines = svg_parser.parse_svg(tmp_file_path)
                
                if show_debug_info:
                    st.success(f"✓ Found {len(all_nodes)} nodes and {len(all_lines)} lines")
                    
                    with st.expander("View Node Distribution"):
                        node_types_count = {}
                        for node in all_nodes:
                            node_type = node['type']
                            node_types_count[node_type] = node_types_count.get(node_type, 0) + 1
                        
                        cols = st.columns(3)
                        cols[0].metric("Input Nodes", node_types_count.get('input', 0))
                        cols[1].metric("Output Nodes", node_types_count.get('output', 0))
                        cols[2].metric("Intermediate Nodes", node_types_count.get('intermediate', 0))
                
                # Step 2: Connect nodes to lines (The "Map-Maker")
                st.subheader("🗺️ Step 2: Map-Making (Connecting Nodes)")
                confirmed_connections = svg_parser.connect_nodes_to_lines(
                    all_nodes, all_lines, threshold=connection_threshold
                )
                
                if show_debug_info:
                    st.success(f"✓ Confirmed {len(confirmed_connections)} connections")
                    
                    if confirmed_connections and st.checkbox("Show First 10 Connections"):
                        st.dataframe(
                            pd.DataFrame(confirmed_connections[:10]),
                            use_container_width=True
                        )
                
                # Step 3: Build graph and trace paths (The "Brain")
                st.subheader("🧠 Step 3: Navigation System (Tracing Paths)")
                G = line_follower.build_graph(all_nodes, confirmed_connections)
                
                # Clean the graph
                G = line_follower.clean_graph(G)
                
                if use_alternative_algorithm:
                    mappings = line_follower.find_all_paths_networkx(G, max_path_length=50)
                else:
                    mappings = line_follower.trace_paths(G, max_depth=50)
                
                # Merge parallel paths to avoid duplicates
                mappings = line_follower.merge_parallel_paths(mappings)
                
                graph_stats = line_follower.get_graph_statistics(G)
                path_analysis = line_follower.analyze_path_complexity(mappings)
                
                # Display key metrics
                st.success(f"✓ Traced {len(mappings)} Input → Output mappings")
                
                col1, col2, col3, col4 = st.columns(4)
                col1.metric("Total Nodes", graph_stats['total_nodes'])
                col2.metric("Total Edges", graph_stats['total_edges'])
                col3.metric("Mappings Found", len(mappings))
                col4.metric("Avg Path Length", f"{path_analysis.get('avg_path_length', 0):.1f}")
                
                # Additional metrics row
                if show_debug_info:
                    col1, col2, col3, col4 = st.columns(4)
                    col1.metric("Direct Connections", path_analysis.get('direct_connections', 0))
                    col2.metric("Avg Intermediates", f"{path_analysis.get('avg_intermediates', 0):.1f}")
                    col3.metric("Is DAG", "✓" if graph_stats.get('is_dag', False) else "✗")
                    col4.metric("Valid Paths", "✓" if graph_stats.get('has_valid_paths', False) else "✗")
                
                # Results section
                st.header("📊 Results")
                
                # Tab layout for different views
                tab1, tab2, tab3, tab4 = st.tabs([
                    "📋 Mappings Table",
                    "📈 Visualizations",
                    "💾 Excel Export",
                    "🔧 Debug Data"
                ])
                
                with tab1:
                    st.subheader("Input → Output Mappings")
                    if mappings:
                        # Create the main mappings table
                        mappings_df = pd.DataFrame([
                            {'Output': m['Output'], 'Input': m['Input']}
                            for m in mappings
                        ])
                        
                        st.dataframe(
                            mappings_df,
                            use_container_width=True,
                            height=400
                        )
                        
                        # Show detailed paths if available
                        if any('Path' in m for m in mappings):
                            st.subheader("Detailed Paths")
                            with st.expander("View all paths with intermediate nodes"):
                                paths_df = pd.DataFrame([
                                    {
                                        'Input': m['Input'],
                                        'Output': m['Output'],
                                        'Path': ' → '.join(m.get('Path', [])),
                                        'Length': m.get('PathLength', len(m.get('Path', []))),
                                        'Intermediates': m.get('IntermediateCount', 0),
                                        'Alternatives': m.get('AlternativePaths', 0)
                                    }
                                    for m in mappings
                                ])
                                st.dataframe(paths_df, use_container_width=True)
                    else:
                        st.warning("⚠️ No mappings found. The SVG might not contain clear input-output connections.")
                        
                        # Show diagnostic info
                        if show_debug_info:
                            st.info("💡 Diagnostic Information:")
                            unreachable = line_follower.find_unreachable_nodes(G)
                            if unreachable['dead_ends']:
                                st.warning(f"Found {len(unreachable['dead_ends'])} dead-end nodes that don't connect inputs to outputs")
                                with st.expander("Show dead-end nodes"):
                                    st.write(unreachable['dead_ends'][:20])
                
                with tab2:
                    st.subheader("Signal Flow Visualizations")
                    
                    # Sankey diagram
                    st.markdown("#### Input → Output Flow (Sankey)")
                    sankey_fig = visualizer.create_mapping_sankey(mappings)
                    st.plotly_chart(sankey_fig, use_container_width=True)
                    
                    # Network visualization
                    st.markdown("#### Complete Network Graph")
                    network_fig = visualizer.create_network_visualization(G, mappings)
                    st.plotly_chart(network_fig, use_container_width=True)
                    
                    # Additional visualizations
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.markdown("#### Connection Matrix")
                        heatmap_fig = visualizer.create_mapping_heatmap(mappings)
                        st.plotly_chart(heatmap_fig, use_container_width=True)
                    
                    with col2:
                        st.markdown("#### Path Length Distribution")
                        hist_fig = visualizer.create_path_length_histogram(mappings)
                        st.plotly_chart(hist_fig, use_container_width=True)
                
                with tab3:
                    st.subheader("Download Complete Analysis")
                    st.markdown("""
                    Download an Excel file containing:
                    - **Mappings**: Output → Input relationships
                    - **Detailed Paths**: Complete signal flow with intermediate nodes
                    - **All Nodes**: Complete node list with types and coordinates
                    - **All Connections**: All detected connections
                    - **Statistics**: Graph analysis statistics
                    """)
                    
                    excel_data = create_excel_export(
                        mappings, all_nodes, confirmed_connections, graph_stats
                    )
                    
                    st.download_button(
                        label="📥 Download Excel Report",
                        data=excel_data,
                        file_name=f"simulink_analysis_{uploaded_file.name.replace('.svg', '')}.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                    )
                
                with tab4:
                    if show_debug_info:
                        st.subheader("Debug Information")
                        
                        st.markdown("#### Graph Statistics")
                        col1, col2 = st.columns(2)
                        with col1:
                            st.json({k: v for k, v in graph_stats.items() if k in 
                                   ['total_nodes', 'total_edges', 'input_nodes', 
                                    'output_nodes', 'intermediate_nodes', 'isolated_nodes']})
                        with col2:
                            st.json({k: v for k, v in graph_stats.items() if k not in 
                                   ['total_nodes', 'total_edges', 'input_nodes', 
                                    'output_nodes', 'intermediate_nodes', 'isolated_nodes']})
                        
                        st.markdown("#### Path Analysis")
                        st.json(path_analysis)
                        
                        # Check for unreachable nodes
                        unreachable = line_follower.find_unreachable_nodes(G)
                        if unreachable['dead_ends']:
                            st.markdown("#### Graph Issues")
                            st.warning(f"⚠️ Found {len(unreachable['dead_ends'])} nodes in dead-end paths")
                            
                            col1, col2 = st.columns(2)
                            with col1:
                                st.markdown("**Unreachable from inputs:**")
                                st.write(unreachable['unreachable_from_inputs'][:10])
                            with col2:
                                st.markdown("**Cannot reach outputs:**")
                                st.write(unreachable['cannot_reach_outputs'][:10])
                        
                        st.markdown("#### Sample Nodes")
                        if all_nodes:
                            st.dataframe(
                                pd.DataFrame(all_nodes[:20]),
                                use_container_width=True
                            )
                        
                        st.markdown("#### Sample Connections")
                        if confirmed_connections:
                            st.dataframe(
                                pd.DataFrame(confirmed_connections[:20]),
                                use_container_width=True
                            )
                    else:
                        st.info("Enable 'Show Debug Information' in the sidebar to view debug data.")
        
        except Exception as e:
            st.error(f"❌ Error processing SVG file: {str(e)}")
            st.exception(e)
        
        finally:
            # Clean up temporary file
            try:
                os.unlink(tmp_file_path)
            except:
                pass
    
    else:
        # Show instructions when no file is uploaded
        st.info("👆 Please upload a Simulink-generated SVG file to begin analysis.")
        
        st.markdown("""
        ### How It Works
        
        This application uses a "robot line follower" approach:
        
        1. **👁️ Vision System** (svgelements): Parses the SVG and calculates absolute coordinates
           by applying all matrix transformations.
        
        2. **🗺️ Map-Maker**: Connects lines to nodes based on geometric proximity,
           creating a "map" of confirmed connections.
        
        3. **🧠 Navigation System** (networkx + BFS): Traces all paths from input nodes 
           to output nodes, automatically passing through intermediate logic blocks.
        
        ### Supported Node Types
        
        - **Outputs**: Names containing `CmmRtm` or `CmmUsrIf`
        - **Inputs**: Names containing `CmmMod`, `CmmSig`, or any signal with underscores/camelCase
        - **Intermediate**: Logic blocks like `AND`, `OR`, `Switch`, `DC`, numbers, etc.
        """)


if __name__ == "__main__":
    main()
