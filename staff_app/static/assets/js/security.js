// Prevent Back Button After Logout
window.onload = function () {
    if (window.history && window.history.pushState) {
        window.history.pushState(null, null, window.location.href);
        window.onpopstate = function () {
            window.history.pushState(null, null, window.location.href);
        };
    }
};

// Auto Logout if user clicks back after logout
function preventBack() {
    window.history.forward();
}
setTimeout("preventBack()", 0);
window.onunload = function () {
    null;
};

// Disable Inspect Element (Right-Click, F12, Ctrl+Shift+I)
document.addEventListener("contextmenu", function (e) {
    e.preventDefault();
        
    // Show "Restricted" text near the cursor
    let restrictedText = document.createElement("div");
    restrictedText.innerText = "Restricted";
    restrictedText.style.position = "absolute";
    restrictedText.style.top = `${e.clientY}px`;
    restrictedText.style.left = `${e.clientX}px`;
    restrictedText.style.backgroundColor = "lightgrey";
    restrictedText.style.color = "white";
    restrictedText.style.padding = "5px";
    restrictedText.style.borderRadius = "5px";
    restrictedText.style.fontSize = "12px";
    restrictedText.style.zIndex = "1000";
    
    document.body.appendChild(restrictedText);

    setTimeout(() => {
        restrictedText.remove();
    }, 1000); // Remove after 1 second
});
document.addEventListener("keydown", function (e) {
    if (
        e.key === "F12" || 
        (e.ctrlKey && e.shiftKey && e.key === "I") || 
        (e.ctrlKey && e.shiftKey && e.key === "J") || 
        (e.ctrlKey && e.key === "U")
    ) {
        e.preventDefault();
    }
});

// Detect Developer Tools (DevTools) Opened
setInterval(function () {
    if (window.outerHeight - window.innerHeight > 200 || window.outerWidth - window.innerWidth > 200) {
        alert("Developer tools detected! Closing the site for security reasons.");
        window.location.href = "/logout"; // Redirect to logout
    }
}, 1000);
