$(document).ready(function () {

    function updateCellAppearance(cell) {
        const value = parseInt(cell.attr('data-value'));
        if (value === 0) {
            cell.css('background-color', 'grey').css('color', '#fff');
        } else if (value === 1) {
            cell.css('background-color', 'black').css('color', '#fff');
        } else if (value === 2) {
            cell.css('background-color', 'white').css('color', '#000');
        }
    }

    // Click event to cycle through values 0 -> 1 -> 2 -> 0
    $('.waveform-input').click(function () {
        let value = parseInt($(this).attr('data-value'));
        value = (value + 1) % 3; // Cycle through 0, 1, 2
        $(this).attr('data-value', value);
        updateCellAppearance($(this)); // Update the appearance based on the new value
    });

    // Load the waveform data and update the grid
    function loadWaveform() {
        $.ajax({
            url: '/get-waveform',
            type: 'GET',
            xhrFields: {
                responseType: 'arraybuffer'
            },
            success: function (data) {
                const waveformArray = new Uint8Array(data);
                if (waveformArray.length === 16 * 30) {
                    let index = 0;
                    $('.waveform-input').each(function () {
                        $(this).attr('data-value', waveformArray[index]);
                        updateCellAppearance($(this));
                        index++;
                    });
                } else {
                    alert('Failed to load waveform data. Invalid format.');
                }
            },
            error: function (xhr, status, error) {
                alert('Failed to load waveform: ' + error);
            }
        });
    }

    // Save the waveform to the server
    $('#saveWaveformBtn').click(function () {
        let waveform = [];

        $('.waveform-input').each(function () {
            waveform.push(parseInt($(this).attr('data-value')));
        });

        $.ajax({
            url: '/set-waveform',
            type: 'POST',
            contentType: 'application/json',
            data: JSON.stringify({ waveform: waveform }),
            success: function (data) {
                if (data.success) {
                    alert('Waveform saved successfully!');
                } else {
                    alert('Failed to save waveform: ' + data.error);
                }
            },
            error: function (xhr, status, error) {
                alert('Failed to save waveform: ' + xhr.responseJSON.error);
            }
        });
    });

    // Initial load of the waveform
    loadWaveform();
});
