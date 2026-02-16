// Additional JavaScript for enhanced functionality

document.addEventListener('DOMContentLoaded', function() {
    // Auto-focus on DAT paste textarea
    const datPaste = document.getElementById('dat-paste');
    if (datPaste) {
        datPaste.focus();
    }
    
    // Format pricing input
    const pricingInput = document.getElementById('pricing');
    if (pricingInput) {
        pricingInput.addEventListener('input', function(e) {
            // Remove any non-numeric characters except decimal
            let value = e.target.value.replace(/[^\d.]/g, '');
            e.target.value = value;
        });
    }
});
