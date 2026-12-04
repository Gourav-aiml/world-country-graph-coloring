# 🌍 Graph Coloring of All Countries on Earth

An implementation of the **Graph Coloring Problem** using real-world geographical data of all 195 countries, based on their shared land borders.

This project applies three graph coloring algorithms — **Greedy, DSATUR, and Branch & Bound** — to determine the minimum number of colors required to color the world map such that no two neighboring countries share the same color.

The project also includes an interactive **Plotly Dash dashboard** for visualizing the colored world map and comparing algorithm performance.

## 📌 Project Overview

The world map is represented as an undirected graph:

- **Vertices:** Countries represented as nodes.
- **Edges:** Shared land borders between countries.
- **Colors:** Different colors assigned to countries.
- **Constraint:** No two countries sharing a land border can have the same color.

The project also incorporates seven ocean nodes to represent coastline connections and provide additional geographical information.

Ocean nodes are structural components and are not included in the actual coloring process.

## 🎯 Project Objectives

- Model all 195 countries as a graph.
- Build an accurate country adjacency dataset.
- Implement multiple graph coloring algorithms.
- Compare algorithm performance and color usage.
- Determine the chromatic number using Branch & Bound.
- Verify the correctness of the generated coloring.
- Develop an interactive dashboard to visualize the results.

## 🧠 Algorithms Implemented

### 1. Greedy Algorithm

- Processes vertices in descending order of degree.
- Assigns the smallest available color to each vertex.
- Produces a valid coloring quickly.
- Does not guarantee an optimal solution.

**Time Complexity:** O(V + E)

### 2. DSATUR Algorithm

- Selects the vertex with the highest saturation degree.
- Saturation degree represents the number of distinct colors used by its neighboring vertices.
- Improves vertex selection compared to the basic Greedy approach.
- Produces a tighter upper bound.

**Time Complexity:** O(V²)

### 3. Branch & Bound

- Uses recursive search to find an optimal coloring.
- Uses DSATUR to obtain an initial upper bound.
- Uses a clique-based lower bound.
- Prunes branches that cannot improve the current best solution.
- Proves the minimum number of colors required.

**Worst-Case Time Complexity:** O(k^V)

## 📊 Final Results

The algorithms were executed on the graph containing 195 countries and 311 land-border edges.

| Algorithm | Colors Used | Valid Coloring | Optimal |
|---|---:|---|---|
| Greedy | 5 | Yes | No guarantee |
| DSATUR | 4 | Yes | No guarantee |
| Branch & Bound | 4 | Yes | Yes |

### Final Computed Statistics

| Metric | Result |
|---|---:|
| Countries | 195 |
| Ocean Nodes | 7 |
| Total Vertices | 202 |
| Land-Border Edges | 311 |
| Coastline Edges | 183 |
| Total Edges | 494 |
| Colors Required | 4 |
| Coastal Countries | 151 |
| Landlocked Countries | 44 |

### 🏆 Optimality Proof

The final chromatic number is:

**χ(G) = 4**

The result is proven using matching upper and lower bounds.

**Upper Bound:**

DSATUR successfully produces a valid coloring using four colors.

Therefore:

χ(G) ≤ 4

**Lower Bound:**

A clique of four mutually bordering countries exists:

- Argentina
- Brazil
- Bolivia
- Paraguay

Since every country in this clique shares a border with every other country, all four must receive different colors.

Therefore:

χ(G) ≥ 4

Since both bounds are equal:

**χ(G) = 4 (PROVEN OPTIMAL)**

## 🗺️ Interactive Dashboard

The project includes a Plotly Dash web application that visualizes the graph coloring results on an interactive world map.

### Dashboard Features

- Interactive world choropleth map.
- Country-wise color visualization.
- Algorithm selection between Greedy, DSATUR and Branch & Bound.
- Live statistics showing vertices, edges and colors used.
- Coloring validity and optimality indicators.
- Runtime comparison between algorithms.
- Hover functionality to view country information.

## 🛠️ Technologies Used

- **Python** – Core implementation and algorithm development.
- **Plotly Dash** – Interactive dashboard.
- **Plotly** – World map visualization.
- **CSV** – Country and border datasets.
- **Graph Theory** – Graph representation and coloring.
- **Git & GitHub** – Version control and project hosting.

## 📁 Project Structure

```text
Graph-Coloring/
│
├── algorithms/
│   ├── Greedy
│   ├── DSATUR
│   └── Branch & Bound
│
├── assets/
│   └── Dashboard assets
│
├── data/
│   ├── countries.csv
│   └── land_borders.csv
│
├── graph/
│   └── Graph construction modules
│
├── tests/
│   └── Algorithm validation tests
│
├── app.py
├── main.py
├── pipeline.py
│
├── requirements.txt
├── .gitignore
└── README.md
```

## ⚙️ Installation & Setup

### Prerequisites

- Python 3.x
- pip
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/Gourav-aiml/graph-coloring.git
```

### 2. Navigate to the Project Directory

```bash
cd graph-coloring
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the Application

```bash
python app.py
```

### 5. Open the Dashboard

Open your browser and visit:

```text
http://127.0.0.1:8050
```

## 🧪 Testing & Validation

The graph coloring implementation was tested against graphs with known chromatic numbers before applying it to the real-world dataset.

| Test Graph | Expected Colors | Result |
|---|---:|---|
| Triangle (K3) | 3 | PASS |
| Cycle (C4) | 2 | PASS |
| Complete Graph (K4) | 4 | PASS |
| Complete Graph (K5) | 5 | PASS |

Additional validation includes:

- Checking graph symmetry.
- Removing duplicate edges.
- Detecting self-loops.
- Verifying that adjacent countries never share the same color.
- Validating the final coloring output.

All four test cases passed successfully.

## 🔍 Data Processing & Modifications

The geographical dataset was processed to maintain consistency and accuracy.

Important modifications include:

- Retaining 195 UN member and observer states.
- Removing the India–Sri Lanka land-border connection because they are separated by the Palk Strait.
- Manually adding Palestine with its relevant border connections.
- Removing duplicate and asymmetric edges.
- Adding seven structural ocean nodes to represent coastline connections.

## 🚀 Future Scope

- Extend the model to include ocean-based country adjacency.
- Compare chromatic numbers under different geographical adjacency definitions.
- Improve algorithm efficiency for larger graphs.
- Add additional graph visualization and analysis features.
- Explore applications in scheduling, frequency allocation and resource optimization.

## 👨‍💻 Author

**Gourav Saha**

B.Tech – Computer Science and Engineering (AI & ML)

Woxsen University

GitHub: [@Gourav-aiml](https://github.com/Gourav-aiml)

**Course:** Design and Analysis of Algorithms

**Faculty:** Dr. Kiran Mayee Adavala

---

⭐ If you find this project interesting, consider giving this repository a star!

**Key Result: The chromatic number of the 195-country land-border graph is exactly 4, proven using Branch & Bound and a four-country clique.**