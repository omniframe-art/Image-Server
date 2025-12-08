$(document).ready(function () {
    console.log('Document ready');
    let imagePreviewUrl = null; 

    let selectedDevice = 3;

    const urlParams = new URLSearchParams(window.location.search);
    const artworkId = urlParams.get('id');
    let horizontal = false;
    
    if (artworkId) {
        loadArtworkData(artworkId);
    }

    document.getElementById('uploadImageForm').addEventListener('submit', function(event) {
        event.preventDefault();
        var formData = new FormData();
        formData.append('image', document.getElementById('imageFile').files[0]);

        console.log('Uploading image...');
        fetch('/artwork/upload-image', {
            method: 'POST',
            body: formData
        }).then(response => response.json())
          .then(data => {
              console.log(data);
              if (data.filename) {
                  localStorage.setItem('image_path', data.filename);
                  // Fetch and display the image, then show cropper
                  fetchImagePreview(data.filename, true);
              }
              if (data.horizontal) {
                horizontal = true;
              }
          }).catch(error => {
              console.error('Error uploading image:', error);
              alert('Failed to upload image: ' + error);
          });
    });

    let debounceTimer;

document.getElementById('contrast').addEventListener('input', function() {
    document.getElementById('contrastValue').textContent = this.value;
    scheduleAdjustments();
});

document.getElementById('brightness').addEventListener('input', function() {
    document.getElementById('brightnessValue').textContent = this.value;
    scheduleAdjustments();
});

document.getElementById('sharpness').addEventListener('input', function() {
    document.getElementById('sharpnessValue').textContent = this.value;
    scheduleAdjustments();
});

document.getElementById('invert').addEventListener('change', function() {
    scheduleAdjustments();
});

document.getElementById('highlights').addEventListener('input', function() {
    document.getElementById('highlightsValue').textContent = this.value;
    scheduleAdjustments();
});

document.getElementById('shadows').addEventListener('input', function() {
    document.getElementById('shadowsValue').textContent = this.value;
    scheduleAdjustments();
});

function scheduleAdjustments() {
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(processAdjustments, 250);  
}

function processAdjustments() {
    var contrast = parseFloat(document.getElementById('contrast').value);
    var brightness = parseFloat(document.getElementById('brightness').value);
    var sharpness = parseFloat(document.getElementById('sharpness').value);
    var highlights = parseFloat(document.getElementById('highlights').value);
    var shadows = parseFloat(document.getElementById('shadows').value);
    var invert = document.getElementById('invert').checked;
    
    const imagePath = localStorage.getItem('image_path');
    
    fetch('/artwork/apply-adjustments', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({
            filename: imagePath, 
            brightness: brightness,
            contrast: contrast,
            sharpness: sharpness,
            highlights: highlights,
            shadows: shadows,
            invert: invert 
        })
    }).then(response => response.blob())
      .then(blob => {
          const url = URL.createObjectURL(blob);
          document.getElementById('imagePreview').src = url;  
      });
}

document.getElementById('saveButton').addEventListener('click', function() {
    const artistName = document.getElementById('artistName').value;
    const artworkName = document.getElementById('artworkName').value;
    const imagePath = localStorage.getItem('image_path');

    fetch('/artwork/save-image', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({
            filename: imagePath,
            artist_name: artistName,
            artwork_name: artworkName,
            artwork_id: artworkId
        })
    }).then(response => response.json())
      .then(data => {
          if (data.success) {
              alert('Image saved and uploaded successfully!');
          } else {
              alert('Failed to save image: ' + data.error);
          }
      });
      
});

document.getElementById('displayButton').addEventListener('click', function() {
    const artistName = document.getElementById('artistName').value;
    const artworkName = document.getElementById('artworkName').value;
    const imagePath = localStorage.getItem('image_path');

    if (!selectedDevice) {
        alert('Please select a device first.');
        return;
    }

    // First save and upload the image
    fetch('/artwork/save-image', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({
            filename: imagePath,
            artist_name: artistName,
            artwork_name: artworkName,
            artwork_id: artworkId
        })
    }).then(response => response.json())
      .then(data => {
          if (data.success && data.filename) {
              // After successful upload, add the image to slot 0
              return fetch(`/add-image/${selectedDevice}/${data.filename}.bin/0`, {
                  method: 'POST'
              });
          } else {
              throw new Error('Failed to save image: ' + data.error);
          }
      })
      .then(response => response.json())
      .then(data => {
          if (data.message.includes('successfully')) {
              alert('Image saved and set to display!');
          } else {
              alert('Failed to set image for display: ' + data.message);
          }
      })
      .catch(error => {
          alert('Error: ' + error.message);
      });
});
    

function fetchImagePreview(filename, showCropper = false) {
    fetch('/artwork/preview-image/' + filename)
        .then(response => response.blob())
        .then(blob => {
            const url = URL.createObjectURL(blob);
            imagePreviewUrl = url;
            document.getElementById('imagePreview').src = url;
            if (showCropper) {
                document.getElementById('cropperImage').src = url;
                $('#cropperModal').modal('show');
            }
        });
}

let cropper = null;

// Initialize Bootstrap modal
$('#cropperModal').on('shown.bs.modal', function () {
    if (cropper) {
        cropper.destroy();
    }
    const image = document.getElementById('cropperImage');

    if (horizontal) {
        cropper = new Cropper(image, {
            aspectRatio: 4/3,
            viewMode: 1,
            autoCropArea: 1,
                background: false,
                zoomable: false
            });
    } else {
        cropper = new Cropper(image, {
            aspectRatio: 3/4,
            viewMode: 1,
            autoCropArea: 1,
            background: false,
            zoomable: false
        });
    }
});

$('#cropperModal').on('hidden.bs.modal', function () {
    if (cropper) {
        cropper.destroy();
        cropper = null;
    }
});

// Crop button click handler
$('#cropButton').click(function() {
    const imagePreview = document.getElementById('imagePreview');
    document.getElementById('cropperImage').src = imagePreview.src;
    $('#cropperModal').modal('show');
});

// Save crop button click handler
$('#cropSave').click(function() {
    if (!cropper) return;
    
    let canvas;
    if (horizontal) {
        canvas = cropper.getCroppedCanvas({
            width: 1600,
            height: 1200
        });
    } else {
        canvas = cropper.getCroppedCanvas({
            width: 1200,
            height: 1600
        });
    }
    
    canvas.toBlob(function(blob) {
        const formData = new FormData();
        const originalName = localStorage.getItem('image_path');
        const croppedName = originalName ? originalName.replace('.', '_cropped.') : 'cropped.jpg';
        formData.append('image', blob, croppedName);
        
        fetch('/artwork/upload-image', {
            method: 'POST',
            body: formData
        })
        .then(response => response.json())
        .then(data => {
            if (data.filename) {
                localStorage.setItem('image_path', data.filename);
                
                // Process the cropped image
                fetch('/artwork/save-crop', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({
                        filename: data.filename
                    })
                })
                .then(response => response.json())
                .then(data => {
                    if (data.success) {
                        // Show the adjustment controls
                        document.getElementById('imageAdjustments').style.display = 'block';
                        // Update the preview and close the modal
                        fetchImagePreview(localStorage.getItem('image_path'));
                        $('#cropperModal').modal('hide');
                    } else {
                        alert('Failed to process cropped image: ' + data.error);
                    }
                })
                .catch(error => {
                    alert('Error processing cropped image: ' + error);
                });
            }
        });
    }, 'image/jpeg');
});

// Add download button handler
document.getElementById('downloadButton').addEventListener('click', function(e) {
    e.preventDefault();
    const imagePreview = document.getElementById('imagePreview');
    if (imagePreview.src) {
        const link = document.createElement('a');
        link.href = imagePreview.src;
        
        const imagePath = localStorage.getItem('image_path');
        const filename = imagePath ? 
            (imagePath.includes('_cropped') ? imagePath : imagePath.replace('.', '_cropped.')) : 
            'processed-image.bmp';
        
        link.download = filename;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
    } else {
        alert('No image available to download');
    }
});

function loadArtworkData(artworkId) {
    console.log('Loading artwork data for ID:', artworkId);
    fetch(`/artwork/load-artwork/${artworkId}`)
        .then(response => response.json())
        .then(data => {
            // Populate form fields
            document.getElementById('artistName').value = data.artist_name;
            document.getElementById('artworkName').value = data.title;
            
            // Set adjustment values
            document.getElementById('brightness').value = data.brightness;
            document.getElementById('brightnessValue').textContent = data.brightness;
            document.getElementById('contrast').value = data.contrast;
            document.getElementById('contrastValue').textContent = data.contrast;
            document.getElementById('sharpness').value = data.sharpness;
            document.getElementById('sharpnessValue').textContent = data.sharpness;
            document.getElementById('highlights').value = data.highlights;
            document.getElementById('highlightsValue').textContent = data.highlights;
            document.getElementById('shadows').value = data.shadows;
            document.getElementById('shadowsValue').textContent = data.shadows;
            document.getElementById('invert').checked = data.invert;
            
            // Set the horizontal orientation
            horizontal = data.horizontal;
            
            // Store the filename for later use
            localStorage.setItem('image_path', data.original_filename);
            
            // Update preview
            fetchImagePreview(data.original_filename);
        })
        .catch(error => {
            console.error('Error loading artwork:', error);
            alert('Failed to load artwork data');
        });
}


});