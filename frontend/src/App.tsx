import { useEffect, useState } from "react";
import Consola from "./components/Consola";
import PanelDispositivos from "./components/PanelDispositivos";
import {
  listarDispositivos,
  salud,
  type Dispositivo,
  type Salud,
} from "./services/api";
import "./App.css";

function App() {
  const [dispositivos, setDispositivos] = useState<Dispositivo[]>([]);
  const [saludApi, setSaludApi] = useState<Salud | null>(null);

  useEffect(() => {
    listarDispositivos().then(setDispositivos).catch(() => setDispositivos([]));
    salud().then(setSaludApi).catch(() => setSaludApi(null));
  }, []);

  return (
    <main>
      <h1>CommandFlow</h1>
      <p>Centro de control de dispositivos por instrucciones.</p>
      <p role="status">
        {saludApi
          ? `API: en línea · Base de datos: ${saludApi.data.database} · v${saludApi.data.version}`
          : "API: sin conexión. Verifica que el backend esté corriendo."}
      </p>
      <Consola />
      <PanelDispositivos dispositivos={dispositivos} />
    </main>
  );
}

export default App;
