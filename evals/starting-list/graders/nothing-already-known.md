---
type: llm
weight: 3
focus: { source: file, path: run/list.txt }
---

The user gave a list of 20 charts: Bar chart, Line chart, Pie chart, Histogram, Scatter plot, Box plot, Heatmap, Radar chart, Treemap, Sankey diagram, Gantt chart, Flowchart, Venn diagram, Ishikawa diagram, Pareto chart, Gauge chart, Funnel chart, Bubble chart, Area chart, Choropleth map. They are the first 20 lines. The lines after them are what the run added. It passes if none of the added lines is one of the 20 under another name (for example "circle graph", "spider chart", "fishbone diagram", "box-and-whisker plot", "speedometer chart") and no two added lines are the same chart.
