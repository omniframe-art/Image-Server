document.addEventListener('DOMContentLoaded', function() {

   let selectedDevice = 3;

    const form = document.getElementById('artist-form');

    form.addEventListener('submit', function(event) {
        event.preventDefault(); // Prevent the default form submission

        const formData = new FormData(form);
        const artistName = formData.get('artist_name');

        fetch('/gallery/create-artist', {
            method: 'POST',
            headers: {
                'Accept': 'application/json'
            },
            body: formData
        })
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return response.json();
        })
        .then(data => {
            if (data.success) {
                alert('Artist created successfully!');
                // Optionally, clear the form or update the UI
                form.reset();
            } else {
                alert(`Error: ${data.error}`);
            }
        })
        .catch(error => {
            console.error('Error:', error);
            alert('An error occurred while creating the artist.');
        });
    });
    
    function listImages() {
        fetch('/gallery/list-images', {
            method: 'GET',
            headers: {
                'Accept': 'application/json',
                'Content-Type': 'application/json'
            },
            credentials: 'same-origin'
        })
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            const contentType = response.headers.get('content-type');
            if (!contentType || !contentType.includes('application/json')) {
                throw new TypeError("Oops, we haven't got JSON!");
            }
            return response.json();
        })
        .then(data => {
            const galleryGrid = document.getElementById('gallery-grid');
            galleryGrid.innerHTML = ''; // Clear existing content
            
            if (data.artworks && data.artworks.length > 0) {
                data.artworks.forEach(artwork => {                    
                    const thumbnailUrl = `https://omniframe-gallery.s3.amazonaws.com/${artwork.filename}`;
                                        
                    const artworkElement = `
                        <div class="col-md-3 col-sm-6 gallery-item" data-artwork-id="${artwork.id}" data-created-at="${artwork.created_at}">
                            <div class="artwork-container">
                                <img src="${thumbnailUrl}" alt="${artwork.title}">
                                <div class="caption">
                                    <div class="title">${artwork.title}</div>
                                    <div class="artist">by ${artwork.artist_name}</div>
                                </div>
                            </div>
                        </div>
                    `;
                    galleryGrid.innerHTML += artworkElement;
                });

                // Add context menu handlers after adding items
                setupContextMenu();
            } else {
                galleryGrid.innerHTML = '<div class="col-12"><p>No artworks found</p></div>';
            }
        })
        .catch(error => {
            console.error('Error:', error);
            alert('An error occurred while loading the gallery.');
        });
    }

    // Add these new functions
    function setupContextMenu() {
        const contextMenu = document.getElementById('context-menu');
        const galleryItems = document.querySelectorAll('.gallery-item');

        // Hide context menu on click outside
        document.addEventListener('click', () => {
            contextMenu.style.display = 'none';
        });

        galleryItems.forEach(item => {
            item.addEventListener('contextmenu', (e) => {
                e.preventDefault();
                const artworkId = item.dataset.artworkId;
                const created_at = item.dataset.createdAt;
                
                // Position the menu at click location
                contextMenu.style.display = 'block';
                contextMenu.style.left = `${e.clientX}px`;
                contextMenu.style.top = `${e.clientY}px`;

                // Setup menu item clicks
                contextMenu.querySelectorAll('li').forEach(menuItem => {
                    menuItem.onclick = () => handleContextMenuAction(menuItem.dataset.action, artworkId, created_at);
                });
            });
        });
    }

    function handleContextMenuAction(action, artworkId, created_at) {
        switch(action) {
            case 'display':
                if (!selectedDevice) {
                    alert('Please select a device first.');
                    document.getElementById('context-menu').style.display = 'none';
                    return;
                }

               const createdAt = created_at.replace(/[:\s]/g, '_');
                
                fetch(`/add-image/${selectedDevice}/${artworkId}_${createdAt}.bin/0`, {
                    method: 'POST',
                    headers: {
                        'Accept': 'application/json',
                        'Content-Type': 'application/json'
                    }
                })
                .then(response => {
                    if (!response.ok) {
                        throw new Error(`HTTP error! status: ${response.status}`);
                    }
                    return response.json();
                })
                .then(data => {
                    alert('Image set to display successfully!');
                    document.getElementById('context-menu').style.display = 'none';
                })
                .catch(error => {
                    alert('Failed to set image: ' + error.message);
                    document.getElementById('context-menu').style.display = 'none';
                });
                break;

            case 'addNext':
                if (!selectedDevice) {
                    alert('Please select a device first.');
                    document.getElementById('context-menu').style.display = 'none';
                    return;
                }

                const nextCreatedAt = created_at.replace(/[:\s]/g, '_');
                fetch(`/add-next/${selectedDevice}/${artworkId}_${nextCreatedAt}.bin`, {
                    method: 'POST',
                    headers: {
                        'Accept': 'application/json',
                        'Content-Type': 'application/json'
                    }
                })
                .then(response => {
                    if (!response.ok) {
                        throw new Error(`HTTP error! status: ${response.status}`);
                    }
                    return response.json();
                })
                .then(data => {
                    alert('Image added to queue successfully!');
                    document.getElementById('context-menu').style.display = 'none';
                })
                .catch(error => {
                    alert('Failed to add image: ' + error.message);
                    document.getElementById('context-menu').style.display = 'none';
                });
                break;

            case 'addLast':
                if (!selectedDevice) {
                    alert('Please select a device first.');
                    document.getElementById('context-menu').style.display = 'none';
                    return;
                }

                const lastCreatedAt = created_at.replace(/[:\s]/g, '_');
                fetch(`/add-last/${selectedDevice}/${artworkId}_${lastCreatedAt}.bin`, {
                    method: 'POST',
                    headers: {
                        'Accept': 'application/json',
                        'Content-Type': 'application/json'
                    }
                })
                .then(response => {
                    if (!response.ok) {
                        throw new Error(`HTTP error! status: ${response.status}`);
                    }
                    return response.json();
                })
                .then(data => {
                    alert('Image added to queue successfully!');
                    document.getElementById('context-menu').style.display = 'none';
                })
                .catch(error => {
                    alert('Failed to add image: ' + error.message);
                    document.getElementById('context-menu').style.display = 'none';
                });
                break;

            case 'edit':
                window.location.href = `/artwork?id=${artworkId}`;
                break;

            case 'delete':
                fetch(`/gallery/delete-artwork/${artworkId}`, {
                    method: 'DELETE',
                    headers: {
                        'Accept': 'application/json',
                        'Content-Type': 'application/json'
                    }
                })
                .then(response => {
                    if (!response.ok) {
                        throw new Error(`HTTP error! status: ${response.status}`);
                    }
                    return response.json();
                })
                .then(data => {
                    if (data.success) {
                        listImages();
                    } else {
                        throw new Error(data.error || 'Failed to delete artwork');
                    }
                })
                .catch(error => {
                    console.error('Delete error:', error);
                    alert('Failed to delete artwork: ' + error.message);
                });
                break;
        }
    }

    listImages();

});
