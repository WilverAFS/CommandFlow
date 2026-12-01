import { useEffect, useState } from "react";
import Consola from "./components/Consola";
import PanelDispositivos from "./components/PanelDispositivos";
import { listarDispositivos, type Dispositivo } from "./services/api";
import "./App.css";

function App() {
  const [dispositivos, setDispositivos] = useState<Dispositivo[]>([]);

  useEffect(() => {
    listarDispositivos().then(setDispositivos).catch(() => setDispositivos([]));
  }, []);

  return (
    <main>
      <h1>CommandFlow</h1>
      <p>Centro de control de dispositivos por instrucciones.</p>
      <Consola />
      <PanelDispositivos dispositivos={dispositivos} />
    </main>
  );
}

export default App;
