"""
SVG Parser - The "Eyes" (Vision System)
Uses svgelements library to extract absolute coordinates of all elements
"""

import re
from typing import List, Dict, Tuple
import svgelements


def _classify_node_type(name: str) -> str:
    """
    Classify a node based on its name.
    
    Rules:
    - 'output': name contains CmmRtm OR CmmUsrIf
    - 'input': name contains CmmMod OR CmmSig
    - 'intermediate': name is DC, AND, OR, Switch, ZeroIdx on, True, False, 
                      LOW_PWR_MD, PRCHRG, ACTV, SNA, or any pure number
    - 'input' (Default): Any other text with underscore (_) or camelCase
    """
    if not name or not name.strip():
        return 'intermediate'
    
    name = name.strip()
    
    # Output signals
    if 'CmmRtm' in name or 'CmmUsrIf' in name:
        return 'output'
    
    # Input signals
    if 'CmmMod' in name or 'CmmSig' in name:
        return 'input'
    
    # Intermediate nodes (logic blocks)
    intermediate_keywords = {
        'DC', 'AND', 'OR', 'Switch', 'ZeroIdx on', 
        'True', 'False', 'LOW_PWR_MD', 'PRCHRG', 
        'ACTV', 'SNA'
    }
    
    if name in intermediate_keywords:
        return 'intermediate'
    
    # Pure numbers are intermediate
    if name.isdigit():
        return 'intermediate'
    
    # Default: anything with underscore or camelCase is an input signal
    # Check for camelCase (at least one lowercase followed by uppercase)
    has_camel_case = bool(re.search(r'[a-z][A-Z]', name))
    has_underscore = '_' in name
    
    if has_underscore or has_camel_case:
        return 'input'
    
    # Final fallback: intermediate
    return 'intermediate'


def parse_svg(svg_path: str) -> Tuple[List[Dict], List[Dict]]:
    """
    Parse SVG file and extract all nodes and lines with absolute coordinates.
    
    Args:
        svg_path: Path to the SVG file
        
    Returns:
        Tuple of (all_nodes, all_lines)
        - all_nodes: List of {'name': str, 'x': float, 'y': float, 'type': str}
        - all_lines: List of {'start': (x, y), 'end': (x, y)}
    """
    all_nodes = []
    all_lines = []
    
    try:
        # Parse SVG using svgelements
        svg = svgelements.SVG.parse(svg_path)
        
        # Iterate through all elements
        for element in svg.elements():
            # Extract text nodes (these are our signal names and logic blocks)
            if isinstance(element, svgelements.Text):
                text_content = element.text
                if not text_content:
                    continue
                
                # Get the absolute bounding box (this handles all transformations)
                bbox = element.bbox()
                if bbox is None:
                    continue
                
                # Calculate center point of the text
                abs_x = (bbox[0] + bbox[2]) / 2
                abs_y = (bbox[1] + bbox[3]) / 2
                
                # Classify the node
                node_type = _classify_node_type(text_content)
                
                all_nodes.append({
                    'name': text_content,
                    'x': abs_x,
                    'y': abs_y,
                    'type': node_type
                })
            
            # Extract polylines (wires/connections)
            elif isinstance(element, svgelements.Polyline):
                if not element.points or len(element.points) < 2:
                    continue
                
                # Get absolute start and end points
                start_point = element.points[0]
                end_point = element.points[-1]
                
                # Apply transformations to get absolute coordinates
                if hasattr(element, 'transform') and element.transform is not None:
                    start_point = element.transform.transform_point(start_point)
                    end_point = element.transform.transform_point(end_point)
                
                all_lines.append({
                    'start': (float(start_point[0]), float(start_point[1])),
                    'end': (float(end_point[0]), float(end_point[1]))
                })
            
            # Extract paths (also used for wires)
            elif isinstance(element, svgelements.Path):
                try:
                    # Get the start and end points using the point() method
                    if len(element) > 0:
                        # Get first and last point of the path
                        start_point = element.point(0, error=1e-5)
                        end_point = element.point(1, error=1e-5)
                        
                        if start_point is not None and end_point is not None:
                            # Extract coordinates (complex numbers)
                            if hasattr(start_point, 'real'):
                                start_x, start_y = start_point.real, start_point.imag
                                end_x, end_y = end_point.real, end_point.imag
                            else:
                                # If already a tuple/list
                                start_x, start_y = start_point[0], start_point[1]
                                end_x, end_y = end_point[0], end_point[1]
                            
                            all_lines.append({
                                'start': (float(start_x), float(start_y)),
                                'end': (float(end_x), float(end_y))
                            })
                except (AttributeError, IndexError, TypeError):
                    # Skip paths that can't be parsed
                    pass
            
            # Also check for Line elements
            elif isinstance(element, svgelements.Line):
                start_point = (element.x1, element.y1)
                end_point = (element.x2, element.y2)
                
                # Apply transformations
                if hasattr(element, 'transform') and element.transform is not None:
                    start_point = element.transform.transform_point(start_point)
                    end_point = element.transform.transform_point(end_point)
                
                all_lines.append({
                    'start': (float(start_point[0]), float(start_point[1])),
                    'end': (float(end_point[0]), float(end_point[1]))
                })
    
    except Exception as e:
        raise Exception(f"Error parsing SVG file: {str(e)}")
    
    return all_nodes, all_lines


def connect_nodes_to_lines(all_nodes: List[Dict], all_lines: List[Dict], 
                           threshold: float = 50.0) -> List[Dict]:
    """
    Connect nodes to lines based on proximity (the "Map-Maker").
    
    Args:
        all_nodes: List of node dictionaries
        all_lines: List of line dictionaries
        threshold: Maximum distance in pixels to consider a connection
        
    Returns:
        List of confirmed connections: [{'from': str, 'to': str}, ...]
    """
    import math
    
    confirmed_connections = []
    
    for line in all_lines:
        start_x, start_y = line['start']
        end_x, end_y = line['end']
        
        # Find nearest node to line start
        nearest_start_node = None
        min_start_dist = float('inf')
        
        for node in all_nodes:
            dist = math.sqrt((node['x'] - start_x)**2 + (node['y'] - start_y)**2)
            if dist < min_start_dist:
                min_start_dist = dist
                nearest_start_node = node
        
        # Find nearest node to line end
        nearest_end_node = None
        min_end_dist = float('inf')
        
        for node in all_nodes:
            dist = math.sqrt((node['x'] - end_x)**2 + (node['y'] - end_y)**2)
            if dist < min_end_dist:
                min_end_dist = dist
                nearest_end_node = node
        
        # Confirm connection if both ends are close enough to nodes
        if (nearest_start_node and nearest_end_node and 
            min_start_dist < threshold and min_end_dist < threshold and
            nearest_start_node['name'] != nearest_end_node['name']):
            
            confirmed_connections.append({
                'from': nearest_start_node['name'],
                'to': nearest_end_node['name']
            })
    
    return confirmed_connections
