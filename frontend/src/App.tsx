import { useEffect, useState } from "react";
import { NavLink, Navigate, Route, Routes } from "react-router-dom";
import Consola from "./components/Consola";
import PanelDispositivos from "./components/PanelDispositivos";
import Historial from "./pages/Historial";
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
      <nav>
        <NavLink to="/">Dashboard</NavLink>
        {" · "}
        <NavLink to="/consola">Consola</NavLink>
        {" · "}
        <NavLink to="/dispositivos">Dispositivos</NavLink>
        {" · "}
        <NavLink to="/historial">Historial</NavLink>
      </nav>
      <Routes>
        <Route
          path="/"
          element={
            <>
              <Consola />
              <PanelDispositivos dispositivos={dispositivos} />
            </>
          }
        />
        <Route path="/consola" element={<Consola />} />
        <Route
          path="/dispositivos"
          element={<PanelDispositivos dispositivos={dispositivos} />}
        />
        <Route path="/historial" element={<Historial />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </main>
  );
}

export default App;
