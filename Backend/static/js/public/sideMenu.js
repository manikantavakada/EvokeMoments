/**
 * Attendee Side Menu – Phase 2
 */


$(function () {

  const DESKTOP_BREAKPOINT = 992;

  function isDesktop() {
    return window.innerWidth >= DESKTOP_BREAKPOINT;
  }

  function openMenu() {
    $("body").addClass(isDesktop() ? "menu-open-desktop" : "menu-open-mobile");
  }

  function closeMenu() {
    $("body").removeClass("menu-open-desktop menu-open-mobile");
  }

  $("#menuToggleBtn").on("click", function () {
    if ($("body").hasClass("menu-open-desktop") || $("body").hasClass("menu-open-mobile")) {
      closeMenu();
    } else {
      openMenu();
    }
  });

  $("#closeMenuBtn, #sideMenuOverlay").on("click", closeMenu);

  $(window).on("resize", closeMenu);

});

/* ===============================
   LOGOUT (DELEGATED + CONFIRM)
================================ */

function logoutBtnAction() {

  pfConfirm(
    {
      title: "Logout",
      message: "Are you sure you want to logout?"
    },
    function (confirmed) {

      if (!confirmed) return;

      const refreshToken = localStorage.getItem("refresh_token");

      $.ajax({
        url: baseUrlClient + "event/enduserlogout/",
        type: "POST",
        data: {
          refresh: refreshToken
        },
        complete: function () {
          // Always logout on frontend (even if token already blacklisted)
          clearEventUserSession();
          window.location.href = "/eventuser/login/";
        }
      });

    }
  );
}



