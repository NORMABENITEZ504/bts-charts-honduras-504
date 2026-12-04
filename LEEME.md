# BTS Charts Honduras (se actualiza solo cada 4 horas)

Archivos:
- index.html            -> la página
- data.json             -> los datos (los genera el robot, no lo edites)
- config.json           -> qué listas leer y qué artistas buscar
- update_charts.py      -> el script que lee kworb.net
- .github/workflows/actualizar.yml -> el horario (cada 4 horas)

## Publicarla (gratis, una sola vez)
1. Crea una cuenta en github.com y un repositorio nuevo, público (ej. bts-charts-honduras).
2. Sube todos los archivos de esta carpeta (Add file > Upload files). Asegúrate de que
   la carpeta ".github" también se suba; si no, créala desde Add file > Create new file
   escribiendo  .github/workflows/actualizar.yml  y pegando su contenido.
3. Settings > Pages > Source: "Deploy from a branch", Branch: main, carpeta / (root) > Save.
4. Pestaña Actions: abre "Actualizar listas" > Run workflow (para generar los primeros datos).
5. Tu página queda en  https://TU-USUARIO.github.io/bts-charts-honduras/

## Cambios fáciles (editar config.json en GitHub, botón del lápiz)
- Agregar otra lista de kworb: copia un bloque de "fuentes" y cambia el id, el nombre y la url.
- Agregar un artista o nombre artístico: añádelo a "artistas".
- Quitar una canción que no sea de BTS (por ejemplo otra persona llamada "V"):
  agrega parte de su nombre en "excluir", ej. ["VendettaNombreDeLaCancion"].
