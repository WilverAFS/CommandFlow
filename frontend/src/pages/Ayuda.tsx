/** Ayuda: cómo funciona CommandFlow desde la consola.
 *
 * Tres partes: dispositivos, notificaciones y correos. Cada parte
 * explica qué hace y muestra comandos de ejemplo en distintos
 * escenarios. Los comandos se escriben en la Consola (una por línea)
 * y se ejecutan con el botón ▶.
 */
export default function Ayuda() {
  return (
    <section aria-label="Ayuda">
      <h2>Ayuda</h2>
      <p>
        CommandFlow se controla escribiendo instrucciones en español en la
        consola. Cada instrucción pasa por el motor (léxico, sintaxis,
        semántica, IR y ejecutor) y el cambio se ve en el panel sin
        recargar. Estas son las tres cosas que se pueden hacer.
      </p>

      <h3>1. Dispositivos</h3>
      <p>
        Los dispositivos son luces, alarmas, ventiladores y climas
        simulados. Se encienden, se apagan, se consultan y se crean
        nuevos desde la consola.
      </p>
      <h4>Encender y apagar</h4>
      <p>Para encender la luz de la sala y apagar la de la cocina:</p>
      <pre>{"ENCENDER led1\nAPAGAR led2"}</pre>
      <p>La alarma se activa y se desactiva (no se enciende):</p>
      <pre>{"ACTIVAR alarma1\nDESACTIVAR alarma1"}</pre>
      <h4>Consultar el estado</h4>
      <p>Para saber si un dispositivo está encendido, o verlos todos:</p>
      <pre>{"CONSULTAR led1\nLISTAR DISPOSITIVOS"}</pre>
      <h4>Que algo pase solo si se cumple una condición</h4>
      <p>
        Si la luz de la sala está encendida, apagarla; si la alarma está
        activada, desactivarla:
      </p>
      <pre>
        {"SI led1 == ENCENDIDO ENTONCES APAGAR led1\nSI alarma1 == ACTIVADA ENTONCES DESACTIVAR alarma1"}
      </pre>
      <h4>Crear, cambiar y eliminar dispositivos</h4>
      <p>
        Para crear un clima nuevo en la recámara, cambiarle la ubicación
        y luego eliminarlo:
      </p>
      <pre>
        {'CREAR DISPOSITIVO clima2 TIPO CLIMA NOMBRE "Recámara"\nACTUALIZAR DISPOSITIVO clima2 UBICACION "Planta alta"\nELIMINAR DISPOSITIVO clima2'}
      </pre>
      <h4>Configurar el clima</h4>
      <p>
        La temperatura va de 16 a 30 °C y el modo es FRIO, VENTILACION o
        AUTOMATICO:
      </p>
      <pre>
        {"CONFIGURAR clima1 TEMPERATURA 26\nCONFIGURAR clima1 MODO FRIO"}
      </pre>

      <h3>2. Notificaciones</h3>
      <p>
        NOTIFICAR deja un mensaje guardado en el sistema, por ejemplo
        para avisar que algo cambió. Las notificaciones se leen en la
        sección <strong>Notificaciones</strong> del menú, donde se pueden
        filtrar por leídas o sin leer, marcar una como leída o marcar
        todas como leídas.
      </p>
      <pre>
        {'NOTIFICAR "Ventana abierta"\nNOTIFICAR "Temperatura ajustada a 24 °C"\nNOTIFICAR "Alarma activada"'}
      </pre>
      <p>
        Cada notificación muestra su mensaje, su fecha y si ya se leyó.
        Sin leer aparecen marcadas; al pulsar «Marcar como leída» dejan
        de aparecer en el filtro de sin leer.
      </p>

      <h3>3. Correos</h3>
      <p>
        ENVIAR CORREO manda un mensaje a una dirección. El correo no
        llega a una bandeja real: va a Mailpit, la bandeja de pruebas
        del sistema, donde se puede ver que llegó con su destinatario,
        asunto y cuerpo.
      </p>
      <pre>
        {'ENVIAR CORREO A "usuario@ejemplo.com" MENSAJE "Hola"\nENVIAR CORREO A "aviso@ejemplo.com" MENSAJE "La alarma se activó"\nENVIAR CORREO A "clima@ejemplo.com" MENSAJE "Temperatura a 26 °C"'}
      </pre>
      <p>
        Tras enviarlo, la consola muestra la sección Correos con el
        destinatario, el mensaje y el estado (enviado). Si el correo no
        se puede enviar, la ejecución termina con errores y el detalle
        queda en el resultado.
      </p>
    </section>
  );
}
