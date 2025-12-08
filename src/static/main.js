$(document).ready(function () {
    console.log('Document ready');
    let selectedDevice = 3;
    let selectedImage = null;
    let selectedIndex = null;
    let voltageChart = null;

    function listDevices() {
        console.log('Fetching device list...');
        $.ajax({
            url: '/get-devices',
            type: 'GET',
            success: function (data) {
                $('#deviceSelection').empty();
                $('#deviceList').empty();
                if (data.devices.length > 0) {
                    console.log('Found devices:', data.devices.length);
                    data.devices.forEach(function (device) {
                        $('#deviceSelection').append(
                            '<button class="btn btn-secondary device-btn" data-serial="' + device.serial_number + '">' +
                            device.serial_number +
                            '</button>'
                        );
                        $('#deviceList').append(
                            '<li>' +
                            'Serial Number: ' + device.serial_number + '<br>' +
                            'IP Address: ' + device.ip_address + '<br>' +
                            'Version: ' + device.version + '<br>' +
                            'Images: ' + device.images + '<br>' +
                            'Battery voltage: ' + device.battery_voltage + '<br>' +
                            'Solar voltage: ' + device.solar_voltage +
                            '</li><br>'
                        );
                    });
                    console.log('Device buttons created');
                } else {
                    $('#deviceSelection').append('<p>No devices found</p>');
                    console.log('No devices found');
                }
            },
            error: function (xhr, status, error) {
                console.error('Failed to list devices:', error);
                alert('Failed to list devices: ' + xhr.responseJSON.message);
            }
        });
    }

    // Device selection handler
    $(document).on('click', '.device-btn', function() {
        console.log('Device button clicked!');
        selectedDevice = $(this).data('serial');
        console.log('Selected device:', selectedDevice);
        
        // Update button styles
        $('.device-btn').removeClass('btn-success').addClass('btn-secondary');
        $(this).removeClass('btn-secondary').addClass('btn-success');
        
        // Update queue display
        updateImageQueue(selectedDevice);
        
        // Update chart
        if (window.voltageChart) {
            console.log('Updating chart for device:', selectedDevice);
            updateVoltageChart(selectedDevice);
        } else {
            console.error('Chart not initialized!');
            initializeVoltageChart();  // Try to initialize if not already done
            if (window.voltageChart) {
                updateVoltageChart(selectedDevice);
            }
        }
    });

    // list images that are in s3
    function listImages() {
        $.ajax({
            url: '/list-images',
            type: 'GET',
            success: function (data) {
                $('#imageSelection').empty();
                if (data.images.length > 0) {
                    data.images.forEach(function (image) {
                        $('#imageSelection').append(
                            '<button class="btn btn-secondary image-btn" data-image="' + image + '">' +
                            image +
                            '</button>'
                        );
                    });
                } else {
                    $('#imageSelection').append('<p>No images found</p>');
                }
            },
            error: function (xhr, status, error) {
                alert('Failed to list images: ' + xhr.responseJSON.error);
            }
        });
    }

    // // image selection
    // $('#imageSelection').on('click', '.image-btn', function () {
    //     selectedImage = $(this).data('image');
    //     $('.image-btn').removeClass('btn-success').addClass('btn-secondary');
    //     $(this).removeClass('btn-secondary').addClass('btn-success');
    // });

    // // index selection
    // $('#indexSelection').on('click', '.index-btn', function () {
    //     selectedIndex = $(this).data('index');
    //     $('.index-btn').removeClass('btn-success').addClass('btn-primary');
    //     $(this).removeClass('btn-primary').addClass('btn-success');
    // });

    // // adding an image to the queue at a specific index
    // $('#addImageBtn').on('click', function () {
    //     if (!selectedDevice || !selectedImage || selectedIndex === null) {
    //         alert('Please select a device, an image, and an index.');
    //         return;
    //     }

    //     $.ajax({
    //         url: '/add-image/' + selectedDevice + '/' + selectedImage + '/' + selectedIndex,
    //         type: 'POST',
    //         success: function (data) {
    //             alert('Image added to queue successfully!');
    //             listDevices(); // refresh to see new queue
    //         },
    //         error: function (xhr, status, error) {
    //             alert('Failed to add image: ' + xhr.responseJSON.message);
    //         }
    //     });
    // });

    // // setting the current index (not currently used in firmware)
    // $('#setCurrent').on('click', '.set-current-btn', function () {
    //     selectedIndex = $(this).data('index'); 
    //     console.log("Selected Index:", selectedIndex);  

    //     if (!selectedDevice) {
    //         alert('Please select a device first.');
    //         return;
    //     }

    //     if (selectedIndex === null || selectedIndex === undefined) {
    //         alert('Please select an index.');
    //         return;
    //     }

    //     $.ajax({
    //         url: '/set-current/' + selectedDevice + '/' + selectedIndex,
    //         type: 'POST',
    //         success: function (data) {
    //             alert('Current image set successfully!');
    //             listDevices(); 
    //         },
    //         error: function (xhr, status, error) {
    //             alert('Failed to set current image: ' + xhr.responseJSON.message);
    //         }
    //     });
    // });

    // initial load of devices and images on page load
    listDevices();
    console.log('Calling initializeVoltageChart');
    initializeVoltageChart();


    // Context menu handler
    $('#imageQueue').on('contextmenu', '.queue-item', function(e) {
        console.log('Context menu triggered');
        e.preventDefault();
        e.stopPropagation();
        
        const index = $(this).data('index');
        console.log('Queue index:', index);
        
        // Remove any existing context menus
        $('.context-menu').remove();
        
        // Create context menu with queue operations
        const contextMenu = $(`
            <div class="context-menu">
                <div class="menu-item move-to-first">Display</div>
                <div class="menu-item remove-from-queue">Remove</div>
            </div>
        `);
        
        // Add to document first so we can get its dimensions
        $('body').append(contextMenu);
        
        // Calculate center position
        const windowHeight = $(window).height();
        const windowWidth = $(window).width();
        const menuHeight = contextMenu.outerHeight();
        const menuWidth = contextMenu.outerWidth();
        
        // Position the menu at the cursor position
        contextMenu.css({
            top: e.pageY + 'px',
            left: e.pageX + 'px'
        });
        
        // Ensure menu stays within viewport bounds
        const menuRight = e.pageX + menuWidth;
        const menuBottom = e.pageY + menuHeight;
        
        if (menuRight > windowWidth) {
            contextMenu.css('left', (e.pageX - menuWidth) + 'px');
        }
        
        if (menuBottom > windowHeight) {
            contextMenu.css('top', (e.pageY - menuHeight) + 'px');
        }
        
        // Handle move to first action
        $('.move-to-first').on('click', function() {
            if (!selectedDevice) {
                alert('Please select a device first.');
                $('.context-menu').remove();
                return;
            }

            const queueItem = $(this).closest('.context-menu').data('queueItem');
            const imageName = queueItem[0]; // Get just the image name from the queue data

            $.ajax({
                url: `/add-image/${selectedDevice}/${imageName}/0`,
                type: 'POST',
                success: function(data) {
                    updateImageQueue(selectedDevice); // Refresh the queue display
                    $('.context-menu').remove();
                },
                error: function(xhr) {
                    alert('Failed to move image: ' + xhr.responseJSON.message);
                    $('.context-menu').remove();
                }
            });
        });

        // Handle remove from queue action
        $('.remove-from-queue').on('click', function() {
            if (!selectedDevice) {
                alert('Please select a device first.');
                $('.context-menu').remove();
                return;
            }

            $.ajax({
                url: `/remove-from-queue/${selectedDevice}/${index}`,
                type: 'POST',
                success: function(data) {
                    updateImageQueue(selectedDevice); // Refresh the queue display
                    $('.context-menu').remove();
                },
                error: function(xhr) {
                    alert('Failed to remove from queue: ' + (xhr.responseJSON?.message || 'Unknown error'));
                    $('.context-menu').remove();
                }
            });
        });

        return false; // Prevent default context menu
    });

    // Close context menu when clicking elsewhere
    $(document).on('click', function() {
        $('.context-menu').remove();
    });

    function initializeVoltageChart() {
        const ctx = document.getElementById('voltageChart');
        if (!ctx) {
            console.error('Could not find voltageChart canvas element');
            return;
        }
    
        if (window.voltageChart instanceof Chart) {
            window.voltageChart.destroy();
        }
    
        window.voltageChart = new Chart(ctx, {
            type: 'line',
            data: {
                labels: [],
                datasets: [
                    {
                        label: 'Battery Voltage',
                        borderColor: '#28a745',
                        data: [],
                        fill: false,
                        tension: 0.4
                    },
                    {
                        label: 'Solar Voltage',
                        borderColor: '#ffc107',
                        data: [],
                        fill: false,
                        tension: 0.4
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    zoom: {
                        zoom: {
                            wheel: { enabled: true },
                            pinch: { enabled: true },
                            mode: 'x'
                        },
                        pan: {
                            enabled: true,
                            mode: 'x'
                        }
                    },
                    legend: {
                        labels: {
                            color: '#F4F4F5'  // Legend text color
                        }
                    }
                },
                scales: {
                    x: {
                        type: 'time',
                        time: {
                            unit: 'minute',
                            displayFormats: {
                                minute: 'HH:mm',
                                hour: 'MMM D, HH:mm',
                                day: 'MMM D'
                            }
                        },
                        grid: {
                            color: 'rgba(70, 70, 70, 0.4)',  // X-axis grid lines
                            borderColor: '#666'  // X-axis border
                        },
                        ticks: {
                            color: '#F4F4F5'  // X-axis labels
                        }
                    },
                    y: {
                        grid: {
                            color: 'rgba(70, 70, 70, 0.4)',  // Y-axis grid lines
                            borderColor: '#666'  // Y-axis border
                        },
                        ticks: {
                            color: '#F4F4F5'  // Y-axis labels
                        }
                    }
                }
            }
        });
    }

    function updateVoltageChart(serial, resolution = '1h') {
        if (!serial || !window.voltageChart) return;
        
        fetch(`/voltage-history/${serial}?resolution=${resolution}`)
            .then(response => response.json())
            .then(data => {
                if (!data || !data.history) return;
                
                const history = data.history;
                
                // Configure time units based on resolution
                const timeUnit = resolution === '1h' ? 'hour' : 
                               resolution === '1d' ? 'day' : 'week';
                
                window.voltageChart.options.scales.x.time.unit = timeUnit;
                window.voltageChart.options.scales.x.time.tooltipFormat = 'YYYY-MM-DD HH:mm:ss';
                window.voltageChart.options.scales.x.adapters = {
                    date: {
                        zone: 'America/New_York'
                    }
                };

                window.voltageChart.data.datasets = [
                    {
                        label: 'Battery Voltage',
                        borderColor: '#28a745',
                        data: history.map(entry => ({
                            x: moment.tz(entry.period, 'America/New_York'),
                            y: entry.battery_voltage
                        })),
                        fill: false,
                        tension: 0.4
                    },
                    {
                        label: 'Solar Voltage',
                        borderColor: '#ffc107',
                        data: history.map(entry => ({
                            x: moment.tz(entry.period, 'America/New_York'),
                            y: entry.solar_voltage
                        })),
                        fill: false,
                        tension: 0.4
                    }
                ];
                
                window.voltageChart.update();
            })
            .catch(error => console.error('Error updating chart:', error));
    }

    // Add event listeners for resolution buttons
    $(document).on('click', '.resolution-btn', function() {
        const resolution = $(this).data('resolution');
        $('.resolution-btn').removeClass('btn-primary').addClass('btn-secondary');
        $(this).removeClass('btn-secondary').addClass('btn-primary');
        if (selectedDevice) {
            updateVoltageChart(selectedDevice, resolution);
        }
    });

    // Initialize with hourly resolution when a device is selected
    function onDeviceSelect(serial) {
        selectedDevice = serial;
        updateVoltageChart(serial, '1h');
    }

    function updateImageQueue(serialNumber) {
        if (!serialNumber) return;
        
        $.ajax({
            url: `/get-image-que/${serialNumber}`,
            type: 'GET',
            success: function(data) {
                $('#imageQueue').empty();
                const queue = data.queue || [];
                console.log(queue);
                queue.forEach((imageData, index) => {
                    const imageName = Array.isArray(imageData) ? imageData[0] : imageData;
                    const expirationTime = Array.isArray(imageData) ? imageData[1] : null;
                    $.ajax({
                        url: `artwork/get-thumbnail-url/${imageName}`,  // Changed URL format
                        type: 'GET',
                        success: function(response) {
                            const thumbnailUrl = response.thumbnail;
                            
                            const queueElement = `
                                <div class="queue-item" data-index="${index}">
                                    <div class="queue-artwork-container">
                                        <img src="${thumbnailUrl}" alt="Queue item ${index + 1}">
                                        <div class="queue-caption">
                                            Position ${index + 1}<br>
                                            ${expirationTime ? new Date(expirationTime + 'Z').toLocaleString('en-US', {
                                                timeZone: 'America/New_York',
                                                month: 'short',
                                                day: 'numeric',
                                                hour: 'numeric',
                                                minute: '2-digit',
                                                hour12: true
                                            }) : 'No expiration'}
                                        </div>
                                    </div>
                                </div>
                            `;
                            $('#imageQueue').append(queueElement);
                        },
                        error: function(xhr, status, error) {
                            console.error(`Failed to get thumbnail URL for ${imageName}:`, error);
                            // Optionally show a placeholder image if thumbnail fetch fails
                            const queueElement = `
                                <div class="queue-item" data-index="${index}">
                                    <div class="queue-artwork-container">
                                        <img src="https://omniframe-gallery.s3.us-east-2.amazonaws.com/omni_dashboard_logo.png" alt="Queue item ${index + 1}">
                                        <div class="queue-caption">
                                            Position ${index + 1}
                                        </div>
                                    </div>
                                </div>
                            `;
                            $('#imageQueue').append(queueElement);
                        }
                    });
                });
            },
            error: function(xhr, status, error) {
                console.error('Failed to fetch queue:', error);
            }
        });
    }

    // Call updateImageQueue on initial load if there's a selected device
    $(document).ready(function() {
        if (selectedDevice) {
            updateImageQueue(selectedDevice);
            updateVoltageChart(selectedDevice, '1h');
        }
    });
});
