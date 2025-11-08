// Function to remove Emergent elements
function removeEmergentElements() {
    // Remove by ID
    const elementsById = ['emergent-badge'];
    elementsById.forEach(id => {
        const el = document.getElementById(id);
        if (el) el.remove();
    });

    // Remove by class name
    const elementsByClass = ['emergent-badge', 'emergent'];
    elementsByClass.forEach(className => {
        document.querySelectorAll(`.${className}`).forEach(el => el.remove());
    });

    // Remove by data attribute
    document.querySelectorAll('[data-emergent]').forEach(el => el.remove());

    // Remove by href containing emergent
    document.querySelectorAll('a[href*="emergent"], a[href*="emergentagent"]').forEach(el => el.remove());

    // Remove iframes
    document.querySelectorAll('iframe').forEach(iframe => {
        if (iframe.src.includes('emergent') || iframe.src.includes('emergentagent')) {
            iframe.remove();
        }
    });
}

// Run on page load
document.addEventListener('DOMContentLoaded', removeEmergentElements);

// Run after a delay to catch dynamically added elements
setTimeout(removeEmergentElements, 1000);
setTimeout(removeEmergentElements, 3000);

// Observe DOM changes to catch any dynamically added elements
const observer = new MutationObserver((mutations) => {
    mutations.forEach(() => {
        removeEmergentElements();
    });
});

observer.observe(document.body, {
    childList: true,
    subtree: true
});
