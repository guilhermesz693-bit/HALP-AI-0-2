const button = document.getElementById('cameraButton');
const video = document.getElementById('video');

button.addEventListener('click', async () => {
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ video: true });
    video.srcObject = stream;
    video.style.display = 'block';
    button.style.display = 'none';
  } catch (err) {
    alert('Não foi possível acessar a câmera.');
    console.error(err);
  }
});
