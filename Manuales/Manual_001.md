# Manual usuario

Ingresar a http://10.22.10.174:5001/ y crear una cuenta. Solo se pueden usar correos @infinite.com, se debe confirmar la cuenta con haciendo click en el link que va a recibir 
![alt text](024.png)

En caso que se olvide el password se puede resetear sin problema usando su correo. 

Una vez adentro, en el drop-zone se puede enviar archivos MP4, AVI, MOV, WAV, MP3 de hasta 5gb. Así mismo documentos de texto en formato DOCX, MD y TXT unicamente. 
![alt text](025.png)

SI el usuario envia un video, el proceso será mas duradero por cuanto se debe extraer el audio, asi luego la transcripción, si por el contrario se envia un archivo de audio el proceso puede ser un poco mas rapido, y aún mas rapido si envia un documento. La aplicación puede detectar en que parte del flujo iniciar dependiendo del archivo que se le envie. 



# Configuración Hugging Face & Ollama


## Ingreso hugginface

ir al link: https://huggingface.co/join

crear una cuenta nueva
![Pagina de inico Hugginface](001.png)

luego completar el formulario, aceptar los terminos y condiciones y Crear Cuenta.
![Completar el perfil](004.png)


Le llegará un mail de confirmación, y se continua con ese link
![alt text](005.png)

una vez allí buscar "speaker-diarization-3.1" 
![alt text](006.png)

![alt text](007.png)

Según dice la pagina se debe agregar alguna información y aceptar el uso del repocitorio. 
![alt text](008.png)

Para esto se puede poner cualquier información

![alt text](009.png)

y se acepta el acceso al repocitorio

Listo con este y se continua de la misma manera con "segmentation-3.0"
![alt text](010.png)

Se completa el formulario y se acepta el uso del respositorio

![alt text](011.png)

Ahora se se deben obtener el token para acceder a los repocitorios, y para eso vamos a Access Tokens en https://huggingface.co/settings/tokens 
![alt text](013.png)
Una vez allí creamos un nuevo token en read únicamente, porque solo eso vamos a usar. 
![alt text](015.png)

Agregamos el nombre para nuestro token y luego presionamos crear
Muy importante, es que el token solo aparecerá una vez y nunca podemos verlo de nuevo por eso es urgente que se guarde en un lugar seguro. 

![alt text](016.png)
(luego de terminado este manual el token que se muestra será deshabilitado)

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

Y este es el toke que se usará en la sección de Hugging face Token: 
![alt text](017.png)

El token queda guardado en su sessión por lo que no es necesario agregarlo cada vez que se ingrese a la aplicación, pero si por alguna razon se compromete el token siempre es buena idea deshabilitarlo, crear una nuevo e ingresarlo de nuevo. El token será usado solo por dicho usuario, y cada usuario debe crear sus propios tokens y aprobar el acceso a los repocitorios "speaker-diarization-3.1" y "segmentation-3.0". 

# Ollama

Se puede usar cualquier cuenta de correo para ingresar a https://ollama.com/

Una vez allí vamos al menú de hamburgueza (las tres lineas en la parte superior derecha) 
![alt text](018.png)

Luego en sign In si ya tiene una cuenta, o en la parte de abajo se muestra "Don't have an account? Sign up" en caso que no tenga una cuenta, el proceso es intuitivo. 
![alt text](019.png)

![alt text](020.png)

Una vez adentro vamos a Settings con https://ollama.com/settings/keys

Y se crea una nueva API Key, se agrega el nombre y listo. 

![alt text](021.png)

![alt text](022.png)

El API Key no aparecerá de nuevo por eso es importante guardarlo en un lugar seguro. 

![alt text](023.png)

5b378f4d1e5d4658acf2cb746fbbbcd6.TSEiniuAJemw5ZKCCJpI8Hh7

Y esa API Key es lo que vamos a agregar en el campo de Ollama Token
![alt text](017.png)

Una vez con todo esto, el usuario puede escoger cual model de Whisper usar para hacer la transcripción. Importante destacar que si el usuario escoge algún modelo de Whisper y envia un documento simplemente no se va a usar el modelo de Whisper. Así mismo si no marca la casilla Generate Minutes with AI, en tal caso no se accede a Ollama para la creación de minutas.

![alt text](026.png)
El usuario puede escoger cualquiera de los descritos, sin embargo para mayor precisión siempre se va a requerir mayor claridad en la grabación y definición en el audio de cada participante, por lo que aunque se utilice un modelo superior, los resultados pueden ser muy similares. 


En la parte de Template Library se disponen una serie de plantillas para crear minutas y el usuario puede escoger cualquiera de esas
![alt text](027.png)

O escoger la que tenga dispuesta para su minuta en "Custom Template (optional):". 

Tambien puede escoger cual modelo de AI utilizar para hacer la minuta, 
![alt text](028.png)

Por defecto se usa Qwen3-VL de 235B, lo cual es mas que suficiente para la tarea. 


La parte de notificaciones es fundamental, ya que en el momento que la aplicación inicie el proceso enviará un mail indicando el inicio, y tambien enviará un mail con la finalización, y con los archivos adjuntos. 
La transcripción en crudo
La minuta en formato md
La minuta en formato DOCX

El proceso puede durar mucho según el tamaño del archivo que se va a procesar, por eso es urgente que si alguien quiero realizar la minuta de alguna reunión, pueda poner en copia a las otras personas para aprovechar los rescursos en el servidor, y utilizar un solo proceso por reunión. Por eso está dispuesto el campo de Aditional email en el cual únicamente se pueden ingresar correos de infinite. 

Este punto es realmente importante debido a la confidencialidad de la información que se pueda hablar en cualquier reunión. 


COn todo esto se presiona Process File y el usuario puede salir de la pagina y el o los usuarios enlistados serán notificados.



