# SVG Simulink Logic Tracer - Usage Guide

## 📋 Table of Contents

1. [Installation](#installation)
2. [Quick Start](#quick-start)
3. [How to Use](#how-to-use)
4. [Understanding the Output](#understanding-the-output)
5. [Configuration Options](#configuration-options)
6. [Troubleshooting](#troubleshooting)
7. [Advanced Usage](#advanced-usage)

---

## 🔧 Installation

### Prerequisites

- Python 3.8 or higher
- pip (Python package manager)

### Step-by-Step Installation

1. **Navigate to the project directory:**
   ```bash
   cd /Users/realtanzy/Desktop/MBRDI/SVG_Parser
   ```

2. **Option A: Use the automatic start script (Recommended)**
   ```bash
   ./start.sh
   ```
   This script will:
   - Create a virtual environment
   - Install all dependencies
   - Start the Streamlit application

3. **Option B: Manual installation**
   ```bash
   # Create virtual environment
   python3 -m venv venv
   
   # Activate virtual environment
   source venv/bin/activate  # On macOS/Linux
   # or
   venv\Scripts\activate  # On Windows
   
   # Install dependencies
   pip install -r requirements.txt
   
   # Run the application
   streamlit run app.py
   ```

---

## 🚀 Quick Start

### 1. Start the Application

```bash
streamlit run app.py
```

The application will open in your browser at `http://localhost:8501`

### 2. Upload Your SVG File

- Click the "Browse files" button
- Select your Simulink-generated SVG file
- The analysis will start automatically

### 3. View Results

- **Mappings Table**: See all Input → Output connections
- **Visualizations**: Interactive charts and graphs
- **Excel Export**: Download complete analysis report

---

## 📖 How to Use

### Preparing Your Simulink Model

1. **Open your Simulink model** in MATLAB/Simulink
2. **Export as SVG**:
   - File → Print → Print to File
   - Choose SVG format
   - Save the file

### Uploading and Analyzing

1. **Upload the SVG** using the file uploader
2. **Wait for processing** (typically 5-30 seconds depending on file size)
3. **Review the metrics**:
   - Total Nodes
   - Total Edges
   - Mappings Found
   - Isolated Nodes

### Exploring Results

#### Mappings Table Tab
- Shows Output → Input relationships
- Sortable and searchable
- Expandable to show detailed paths with intermediate nodes

#### Visualizations Tab
- **Sankey Diagram**: Flow visualization from inputs to outputs
- **Network Graph**: Interactive node-and-edge visualization
- **Connection Matrix**: Heatmap showing which inputs connect to which outputs
- **Path Length Distribution**: Histogram of path complexities

#### Excel Export Tab
- Download a comprehensive Excel workbook with 5 sheets:
  1. **Mappings**: Output → Input relationships
  2. **Detailed Paths**: Complete signal flow with intermediate nodes
  3. **All Nodes**: Node list with types and coordinates
  4. **All Connections**: All detected connections
  5. **Statistics**: Graph analysis metrics

#### Debug Data Tab
- View internal processing details
- Sample nodes and connections
- Graph statistics in JSON format

---

## ⚙️ Configuration Options

### Connection Threshold

**Location**: Sidebar → "Connection Threshold (pixels)"

**What it does**: Determines how close a line must be to a node to be considered connected

**When to adjust**:
- **Increase** (60-100px) if connections are missing
- **Decrease** (20-40px) if too many false connections appear

**Recommended**: 50px (default)

### Alternative Path Finding

**Location**: Sidebar → "Use Alternative Path Finding"

**What it does**: Uses NetworkX's `all_simple_paths` instead of BFS

**When to use**:
- When you need more comprehensive path discovery
- When the default BFS misses some paths

**Note**: This is slower on large diagrams (>500 nodes)

### Show Debug Information

**Location**: Sidebar → "Show Debug Information"

**What it does**: Shows detailed processing information

**When to use**:
- During initial setup to verify parsing
- When troubleshooting connection issues
- To understand the internal processing flow

---

## 🐛 Troubleshooting

### Problem: "No mappings found"

**Possible causes**:
1. SVG doesn't contain expected signal names
2. Connection threshold is too low
3. Node names don't match classification rules

**Solutions**:
1. Check node names in Debug Data tab
2. Increase connection threshold to 75-100px
3. Verify signal naming conventions:
   - Outputs should contain: `CmmRtm` or `CmmUsrIf`
   - Inputs should contain: `CmmMod`, `CmmSig`, or have underscores/camelCase

### Problem: "Too many/wrong connections"

**Possible causes**:
1. Connection threshold is too high
2. SVG has overlapping elements

**Solutions**:
1. Decrease connection threshold to 30-40px
2. Enable "Show Debug Information" to see all detected connections
3. Check the "All Connections" sheet in Excel export

### Problem: "Application is slow"

**Possible causes**:
1. Very large SVG file (>1000 nodes)
2. Alternative path finding is enabled
3. Complex diagram with many intermediate nodes

**Solutions**:
1. Disable "Use Alternative Path Finding"
2. Split large diagrams into smaller sections
3. Close other browser tabs

### Problem: "Import errors when starting"

**Error**: `ModuleNotFoundError: No module named 'streamlit'`

**Solution**:
```bash
# Ensure virtual environment is activated
source venv/bin/activate

# Reinstall dependencies
pip install -r requirements.txt
```

---

## 🔬 Advanced Usage

### Testing Without the UI

Use the test script to analyze SVG files from the command line:

```bash
python test_parser.py path/to/your/file.svg
```

This will:
- Test node classification
- Parse the SVG
- Find connections
- Build the graph
- Display all mappings in the terminal

### Customizing Node Classification

Edit `svg_parser.py`, function `_classify_node_type()`:

```python
def _classify_node_type(name: str) -> str:
    # Add your custom rules here
    if 'MyCustomOutput' in name:
        return 'output'
    
    if 'MyCustomInput' in name:
        return 'input'
    
    # ... rest of the function
```

### Adjusting Visualization Styles

Edit `visualizer.py` to customize:
- Colors: Modify the `colors` dictionary
- Layout: Change the `pos = nx.spring_layout()` parameters
- Size: Adjust `marker=dict(size=15, ...)`

### Batch Processing Multiple Files

Create a Python script:

```python
import svg_parser
import line_follower
from pathlib import Path

svg_files = Path('path/to/svg/folder').glob('*.svg')

for svg_file in svg_files:
    print(f"Processing {svg_file.name}...")
    nodes, lines = svg_parser.parse_svg(str(svg_file))
    connections = svg_parser.connect_nodes_to_lines(nodes, lines)
    G = line_follower.build_graph(nodes, connections)
    mappings = line_follower.trace_paths(G)
    print(f"  Found {len(mappings)} mappings")
```

### Exporting to Other Formats

The application uses pandas DataFrames internally. You can modify `app.py` to export to CSV, JSON, etc.:

```python
# In create_excel_export function, add:
mappings_df.to_csv('output.csv', index=False)
mappings_df.to_json('output.json', orient='records')
```

---

## 📊 Understanding Node Types

### Output Nodes
- **Identifier**: Contains `CmmRtm` or `CmmUsrIf`
- **Purpose**: Final destinations of signals
- **Example**: `CmmRtm_PowerMode`, `CmmUsrIf_Status`
- **Color**: Red in visualizations

### Input Nodes
- **Identifier**: Contains `CmmMod`, `CmmSig`, or has underscores/camelCase
- **Purpose**: Signal sources
- **Example**: `CmmMod_Request`, `vehicle_speed`, `batteryVoltage`
- **Color**: Blue in visualizations

### Intermediate Nodes
- **Identifier**: Logic blocks and constants
- **Purpose**: Pass-through processing elements
- **Examples**: `AND`, `OR`, `Switch`, `DC`, `123`, `True`, `False`
- **Color**: Gray in visualizations
- **Behavior**: Signals flow through them automatically

---

## 💡 Best Practices

1. **Export SVGs at high quality** from Simulink for better parsing
2. **Use consistent naming conventions** for signals
3. **Start with default settings** before adjusting thresholds
4. **Review the Debug Data** tab for complex diagrams
5. **Export to Excel** for detailed analysis and documentation
6. **Use the Network Graph** to visually verify connections

---

## 📞 Support

If you encounter issues:

1. Check the [Troubleshooting](#troubleshooting) section
2. Enable "Show Debug Information" to see what's being parsed
3. Run `python test_parser.py your_file.svg` for detailed diagnostics
4. Review the sample nodes and connections in Debug Data tab

---

## 🎯 Quick Reference

| Task | Command/Action |
|------|----------------|
| Start application | `streamlit run app.py` |
| Run tests | `python test_parser.py file.svg` |
| Adjust connections | Change "Connection Threshold" slider |
| Export results | Click "Download Excel Report" |
| View signal flow | Go to "Visualizations" tab |
| Debug issues | Enable "Show Debug Information" |

---

Happy analyzing! 🤖
