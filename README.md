# SVG Simulink Logic Tracer 🤖

A robust Python Streamlit application that functions as a "robot line follower" to parse Simulink-generated SVG files and trace complete signal flow from Start Nodes (Inputs) to End Nodes (Outputs).

## 🎯 Project Overview

This application solves the "coordinate hell" problem in SVG parsing by using geometric analysis to trace signal paths through Simulink diagrams. It treats all intermediate logic blocks as "pass-through" connections and finds all Input → Output mappings.

### The "Robot" Approach

1. **👁️ The "Eyes" (Vision System)**: Uses `svgelements` library to extract absolute coordinates by applying all matrix transformations
2. **🗺️ The "Map-Maker"**: Connects lines to nodes based on geometric proximity
3. **🧠 The "Brain" (Navigation System)**: Uses `networkx` with BFS to trace paths from inputs to outputs

## 🚀 Quick Start

### Installation

1. Clone or download this repository
2. Install dependencies:

```bash
pip install -r requirements.txt
```

### Running the Application

```bash
streamlit run app.py
```

The application will open in your default web browser at `http://localhost:8501`

## 📁 Project Structure

```
SVG_Parser/
├── app.py                  # Main Streamlit interface
├── svg_parser.py           # Vision system (SVG parsing with svgelements)
├── line_follower.py        # Navigation system (path tracing with networkx)
├── visualizer.py           # Plotly visualizations
├── requirements.txt        # Python dependencies
└── README.md              # This file
```

## 🔧 Features

### Core Functionality

- **SVG Parsing**: Handles nested `<g>` elements with complex `transform="matrix(...)"` attributes
- **Geometric Analysis**: Calculates absolute coordinates for all text nodes and lines
- **Node Classification**: Automatically classifies nodes as Input, Output, or Intermediate
- **Path Tracing**: Uses BFS to find all paths from inputs to outputs through intermediate nodes
- **Pass-Through Logic**: Intermediate nodes don't stop the trace; signals flow through them

### Node Classification Rules

- **Output**: Names containing `CmmRtm` or `CmmUsrIf`
- **Input**: Names containing `CmmMod`, `CmmSig`, or any signal with underscores/camelCase
- **Intermediate**: Logic blocks like `AND`, `OR`, `Switch`, `DC`, `True`, `False`, numbers, etc.

### Output Formats

1. **Interactive Table**: Searchable and sortable Output → Input mappings
2. **Excel Export**: Multi-sheet workbook with:
   - Mappings (Output → Input)
   - Detailed Paths (with intermediate nodes)
   - All Nodes (with coordinates and types)
   - All Connections
   - Statistics
3. **Visualizations**:
   - Sankey diagram of signal flow
   - Interactive network graph
   - Connection heatmap
   - Path length distribution

## 🎨 User Interface

### Main Features

- **File Upload**: Drag-and-drop SVG file upload
- **Configuration Sidebar**:
  - Connection threshold adjustment (10-200 pixels)
  - Alternative path-finding algorithm toggle
  - Debug information display toggle
- **Results Tabs**:
  - Mappings Table
  - Visualizations
  - Excel Export
  - Debug Data

### Metrics Display

- Total Nodes
- Total Edges
- Mappings Found
- Isolated Nodes
- Node type distribution (Input/Output/Intermediate)

## 🔬 Technical Details

### Libraries Used

- **svgelements**: Geometric SVG parsing with transformation support
- **networkx**: Graph construction and path-finding algorithms
- **streamlit**: Web application framework
- **pandas**: Data manipulation and Excel export
- **plotly**: Interactive visualizations
- **openpyxl**: Excel file writing

### Algorithms

1. **Coordinate Extraction**: Uses `svgelements.bbox()` to get transformed bounding boxes
2. **Connection Detection**: Euclidean distance with configurable threshold
3. **Path Tracing**: Breadth-First Search (BFS) with cycle detection
4. **Alternative**: NetworkX `all_simple_paths` for comprehensive search

### Connection Threshold

The default threshold of 50 pixels works well for most Simulink diagrams. Adjust this value if:
- **Too few connections**: Increase threshold (diagram has large spacing)
- **Too many connections**: Decrease threshold (diagram is compact)

## 📊 Example Workflow

1. Export your Simulink model as SVG
2. Upload the SVG file to the application
3. Review the parsed nodes and connections
4. Examine the Input → Output mappings
5. Download the Excel report for further analysis
6. Use visualizations to understand signal flow

## 🐛 Troubleshooting

### No mappings found

- Check if your SVG contains the expected signal names (CmmRtm, CmmMod, etc.)
- Adjust the connection threshold
- Enable debug information to see parsed nodes

### Missing connections

- Increase the connection threshold
- Check if the SVG has unusual coordinate systems
- Verify that signal names match the classification rules

### Performance issues

- For very large diagrams (>1000 nodes), disable alternative path finding
- Consider splitting the diagram into smaller sections

## 🤝 Contributing

This is a production-ready tool built for Simulink SVG analysis. Feel free to:
- Report issues
- Suggest improvements
- Add new visualization types
- Extend node classification rules

## 📝 License

This project is provided as-is for Simulink analysis purposes.

## 🙏 Acknowledgments

Built using the "robot line follower" analogy for geometric SVG analysis, leveraging:
- `svgelements` for accurate coordinate extraction
- `networkx` for robust graph-based path tracing
- `streamlit` for rapid application development
