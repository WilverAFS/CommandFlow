import { useState } from "react";
import { ejecutar } from "../services/api";

/** Consola de instrucciones: el usuario escribe comandos y ve el resultado. */
export default function Consola() {
  const [texto, setTexto] = useState("");
  const [resultado, setResultado] = useState("");

  async function alEjecutar() {
    try {
      const res = await ejecutar(texto);
      setResultado(JSON.stringify(res, null, 2));
    } catch {
      setResultado("Error: no se pudo contactar con el backend.");
    }
  }

  return (
    <section>
      <h2>Consola</h2>
      <textarea
        rows={6}
        value={texto}
        onChange={(e) => setTexto(e.target.value)}
        placeholder={"ENCENDER led1"}
      />
      <button type="button" onClick={alEjecutar}>
        Ejecutar
      </button>
      {resultado && <pre>{resultado}</pre>}
    </section>
  );
}
