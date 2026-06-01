import React, { useState } from 'react';
import { ReactFlowProvider, type Node } from '@xyflow/react';
import Sidebar from './components/Sidebar';
import Graph from './components/Graph';
import DetailPanel from './components/DetailPanel';

function IDEXIS_App() {
  const [selectedNode, setSelectedNode] = useState<Node | null>(null);

  // Note: Selection change needs to be handled inside a child of ReactFlowProvider
  // We'll pass the setter down to the Graph component instead for simplicity in this MVP
  
  return (
    <div className="flex h-screen w-screen overflow-hidden bg-background text-foreground select-none">
      <Sidebar />
      <Graph onSelectNode={setSelectedNode} />
      <DetailPanel selectedNode={selectedNode} />
    </div>
  );
}

export default function App() {
  return (
    <ReactFlowProvider>
      <IDEXIS_App />
    </ReactFlowProvider>
  );
}
