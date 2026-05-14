$(function () {
  if (typeof pageData !== "undefined" && pageData) {
    var result = pageData;
    
    if (result.status === "success") {
        addEventUserSession(result);
    }
    show_StatusModal(result.message, result.status);
    setTimeout(() => {
      window.location.href = result.redirect_url;
    }, 1500);
  }

});