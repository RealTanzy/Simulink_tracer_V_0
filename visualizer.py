"""
Visualizer - Creates Plotly visualizations for the signal flow
"""

from typing import List, Dict
import plotly.graph_objects as go
import plotly.express as px
import networkx as nx


def create_network_visualization(G: nx.DiGraph, mappings: List[Dict]) -> go.Figure:
    """
    Create an interactive network visualization using Plotly.
    
    Args:
        G: NetworkX directed graph
        mappings: List of Input->Output mappings
        
    Returns:
        Plotly figure object
    """
    # Use spring layout for positioning
    pos = nx.spring_layout(G, k=2, iterations=50, seed=42)
    
    # Prepare edge traces
    edge_traces = []
    
    for edge in G.edges():
        x0, y0 = pos[edge[0]]
        x1, y1 = pos[edge[1]]
        
        edge_trace = go.Scatter(
            x=[x0, x1, None],
            y=[y0, y1, None],
            mode='lines',
            line=dict(width=1, color='#888'),
            hoverinfo='none',
            showlegend=False
        )
        edge_traces.append(edge_trace)
    
    # Prepare node traces by type
    node_traces = {}
    node_types = ['input', 'output', 'intermediate']
    colors = {'input': '#3498db', 'output': '#e74c3c', 'intermediate': '#95a5a6'}
    
    for node_type in node_types:
        node_traces[node_type] = {
            'x': [],
            'y': [],
            'text': [],
            'customdata': []
        }
    
    for node, data in G.nodes(data=True):
        if node not in pos:
            continue
        
        x, y = pos[node]
        node_type = data.get('type', 'intermediate')
        
        node_traces[node_type]['x'].append(x)
        node_traces[node_type]['y'].append(y)
        node_traces[node_type]['text'].append(node)
        
        # Count connections
        in_degree = G.in_degree(node)
        out_degree = G.out_degree(node)
        node_traces[node_type]['customdata'].append(f"In: {in_degree}, Out: {out_degree}")
    
    # Create scatter traces for each node type
    scatter_traces = []
    
    for node_type in node_types:
        if node_traces[node_type]['x']:
            scatter = go.Scatter(
                x=node_traces[node_type]['x'],
                y=node_traces[node_type]['y'],
                mode='markers+text',
                name=node_type.capitalize(),
                text=node_traces[node_type]['text'],
                textposition='top center',
                marker=dict(
                    size=15,
                    color=colors[node_type],
                    line=dict(width=2, color='white')
                ),
                hovertemplate='<b>%{text}</b><br>%{customdata}<extra></extra>',
                customdata=node_traces[node_type]['customdata']
            )
            scatter_traces.append(scatter)
    
    # Create figure
    fig = go.Figure(data=edge_traces + scatter_traces)
    
    fig.update_layout(
        title='Signal Flow Network',
        showlegend=True,
        hovermode='closest',
        margin=dict(b=20, l=5, r=5, t=40),
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        plot_bgcolor='white',
        height=700
    )
    
    return fig


def create_mapping_sankey(mappings: List[Dict]) -> go.Figure:
    """
    Create a Sankey diagram showing Input -> Output mappings.
    
    Args:
        mappings: List of mappings with 'Input' and 'Output' keys
        
    Returns:
        Plotly figure object
    """
    if not mappings:
        # Return empty figure
        fig = go.Figure()
        fig.add_annotation(
            text="No mappings found",
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False,
            font=dict(size=20)
        )
        return fig
    
    # Create unique lists of inputs and outputs
    all_inputs = list(set(m['Input'] for m in mappings))
    all_outputs = list(set(m['Output'] for m in mappings))
    
    # Create node labels (inputs first, then outputs)
    node_labels = all_inputs + all_outputs
    
    # Create mapping of names to indices
    node_indices = {name: idx for idx, name in enumerate(node_labels)}
    
    # Create links
    source_indices = []
    target_indices = []
    values = []
    
    for mapping in mappings:
        source_indices.append(node_indices[mapping['Input']])
        target_indices.append(node_indices[mapping['Output']])
        values.append(1)  # Each connection has equal weight
    
    # Create Sankey diagram
    fig = go.Figure(data=[go.Sankey(
        node=dict(
            pad=15,
            thickness=20,
            line=dict(color='black', width=0.5),
            label=node_labels,
            color=['#3498db'] * len(all_inputs) + ['#e74c3c'] * len(all_outputs)
        ),
        link=dict(
            source=source_indices,
            target=target_indices,
            value=values,
            color='rgba(52, 152, 219, 0.3)'
        )
    )])
    
    fig.update_layout(
        title='Input → Output Signal Flow (Sankey Diagram)',
        font=dict(size=10),
        height=600
    )
    
    return fig


def create_mapping_heatmap(mappings: List[Dict]) -> go.Figure:
    """
    Create a heatmap showing which inputs connect to which outputs.
    
    Args:
        mappings: List of mappings with 'Input' and 'Output' keys
        
    Returns:
        Plotly figure object
    """
    if not mappings:
        fig = go.Figure()
        fig.add_annotation(
            text="No mappings found",
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False,
            font=dict(size=20)
        )
        return fig
    
    # Get unique inputs and outputs
    all_inputs = sorted(set(m['Input'] for m in mappings))
    all_outputs = sorted(set(m['Output'] for m in mappings))
    
    # Create matrix
    matrix = [[0 for _ in all_outputs] for _ in all_inputs]
    
    for mapping in mappings:
        i = all_inputs.index(mapping['Input'])
        j = all_outputs.index(mapping['Output'])
        matrix[i][j] = 1
    
    # Create heatmap
    fig = go.Figure(data=go.Heatmap(
        z=matrix,
        x=all_outputs,
        y=all_inputs,
        colorscale=[[0, '#ecf0f1'], [1, '#3498db']],
        showscale=False,
        hovertemplate='Input: %{y}<br>Output: %{x}<br>Connected: %{z}<extra></extra>'
    ))
    
    fig.update_layout(
        title='Input-Output Connection Matrix',
        xaxis_title='Outputs',
        yaxis_title='Inputs',
        height=max(400, len(all_inputs) * 20),
        xaxis=dict(tickangle=-45),
    )
    
    return fig


def create_path_length_histogram(mappings: List[Dict]) -> go.Figure:
    """
    Create a histogram showing the distribution of path lengths.
    
    Args:
        mappings: List of mappings with 'Path' key
        
    Returns:
        Plotly figure object
    """
    if not mappings or not any('Path' in m for m in mappings):
        fig = go.Figure()
        fig.add_annotation(
            text="No path data available",
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False,
            font=dict(size=20)
        )
        return fig
    
    path_lengths = [len(m.get('Path', [])) for m in mappings if 'Path' in m]
    
    fig = go.Figure(data=[go.Histogram(
        x=path_lengths,
        nbinsx=max(5, max(path_lengths) - min(path_lengths) + 1),
        marker_color='#3498db'
    )])
    
    fig.update_layout(
        title='Distribution of Path Lengths',
        xaxis_title='Path Length (number of nodes)',
        yaxis_title='Count',
        height=400,
        bargap=0.1
    )
    
    return fig
