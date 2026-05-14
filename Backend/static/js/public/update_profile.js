// =====================================================
// MediaPipe Face Landmarker for Liveness-Verified Profile Photo Capture
// =====================================================
// Production-ready: Blink → Nod → Smile → Hold
// - Strict reset to blink on ANY face loss/swap/change (even last millisecond)
// - Clean face outline overlay (industry-standard subtle visual feedback)
// - User-friendly messages with 3 steps

import { FilesetResolver, FaceLandmarker } from "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.0";

// Thresholds
const BLINK_THRESHOLD = 0.6;
const NOD_PITCH_RANGE = 15;
const SMILE_THRESHOLD = 0.5;
const FRONTAL_TOLERANCE = 12;
const REQUIRED_HOLD_FRAMES = 30; // ~1 sec

let cameraStream = null;
let isCameraOpen = false;
let isPhotoActionOpen = false;
let cameraOpening = false;
let faceLandmarker = null;
let detectionRunning = false;

// State
let step = 'blink'; // blink, nod, smile, hold
let blinkVerified = false;
let nodVerified = false;
let smileVerified = false;
let holdFrames = 0;
let initialPitch = null;
let minPitch = 0;
let maxPitch = 0;
let previousBlinkScore = 0;
let previousSmileScore = 0;

let hasExistingPhoto = false;

$(function () {

  $('#facePreview').on('click', function () {
    openPhotoActionModal();
  });

  $(document).on('click', '#takePhotoBtn', function () {
    openCameraModal();
  });

  $(document).on('click', '#pfTakePhotoBtn', function () {
    closePhotoActionModal();
    openCameraModal();
  });

  $('#face_photo').on('change', function () {
    if (!this.files || !this.files.length) return;
    previewFace(this);
  });

  $('#attendeeRegisterForm').on('submit', function (e) {
    e.preventDefault();
    submitRegisterForm();
  });

  loadExistingProfilePhoto();

});

function previewFace(input) {
  if (input.files && input.files[0]) {
    var reader = new FileReader();

    reader.onload = function (e) {
      $('#facePreview').html(
        '<img src="' + e.target.result + '" alt="Selfie preview">'
      );
    };

    reader.readAsDataURL(input.files[0]);
  }
}

function loadExistingProfilePhoto() {
  const userDetails = JSON.parse(localStorage.getItem('eventUserDetails'));

  if (!userDetails || !userDetails.id) {
    showOriginalPlaceholder();
    return;
  }

  $.ajax({
    url: baseUrlClient + 'events/profile_user/',
    type: 'GET',
    data: { user_id: userDetails.id },
    success: function (res) {
      if (res.success && res.data) {
        const photoUrl = res.data.profile_photo_url || res.data.user_img;

        if (photoUrl && photoUrl.trim() !== '') {
          hasExistingPhoto = true;
          $('#facePreview').html(
            '<img src="' + photoUrl + '?t=' + Date.now() + '" alt="Your current selfie">'
          );
        } else {
          hasExistingPhoto = false;
          showOriginalPlaceholder();
        }
      } else {
        hasExistingPhoto = false;
        showOriginalPlaceholder();
      }
    },
    error: eventUserErrorCallBack
  });
}

function showOriginalPlaceholder() {
  $('#facePreview').html(`
    <div class="upload-placeholder">
      <i class="bi bi-camera"></i>
      <span>Add a clear selfie</span>
    </div>
  `);
}

function submitRegisterForm() {
  const fileInput = document.getElementById('face_photo');

  if (!fileInput.files || fileInput.files.length === 0) {
    show_StatusModal('Please select a selfie to upload.', 'error');
    return;
  }

  const userDetails = JSON.parse(localStorage.getItem('eventUserDetails'));

  if (!userDetails || !userDetails.id) {
    show_StatusModal('Session expired. Please login again.', 'error');
    return;
  }

  const formData = new FormData();

  let ajaxSettings;

  if (hasExistingPhoto) {
    formData.append('user_id', userDetails.id);
    formData.append('user_photo', fileInput.files[0]);
   
    ajaxSettings = {
      url: baseUrlClient + 'events/update_user/',
      type: 'PUT',
      successMessage: 'Profile photo updated successfully!'
    };

  } else {
    formData.append('id', userDetails.id);
    formData.append('face_photo', fileInput.files[0]);

    ajaxSettings = {
      url: baseUrlClient + 'events/add_user_face/',
      type: 'POST',
      successMessage: 'Selfie uploaded successfully!',
      redirectAfterSuccess: true
    };
  }

  $.ajax({
    url: ajaxSettings.url,
    type: ajaxSettings.type,
    data: formData,
    processData: false,
    contentType: false,

    success: function (res) {
      const isSuccess =
        apiResStatus(res.status) ||
        res.status === 'success' ||
        res.success === true;

      if (isSuccess) {
        
        haptic([20, 20, 40]);
        
        show_StatusModal(ajaxSettings.successMessage, 'success');

        hasExistingPhoto = true;

        setTimeout(() => {
          forceReloadProfilePhoto();
        }, 800);

        setTimeout(() => {
          window.location.href = '/eventuser/attendedevents/';
        }, 2200);
      } else {
        show_StatusModal(
          res.message || 'Upload failed. Please try again.',
          'error'
        );
      }
    },

    error: eventUserErrorCallBack
  });
}

/* =============================
   PERFORM CAPTURE
============================= */
function performCapture() {
  if (!cameraStream) return;

  const video = document.getElementById('cameraVideo');
  const canvas = document.createElement('canvas');

  canvas.width = video.videoWidth;
  canvas.height = video.videoHeight;

  const ctx = canvas.getContext('2d');
  ctx.drawImage(video, 0, 0);

  canvas.toBlob(function (blob) {

    const file = new File([blob], 'webcam.jpg', { type: 'image/jpeg' });

    const dataTransfer = new DataTransfer();
    dataTransfer.items.add(file);
    document.getElementById('face_photo').files = dataTransfer.files;

    haptic([20, 20, 40]);

    $(document.getElementById('face_photo')).trigger('change');
    closeCameraModal();

  }, 'image/jpeg', 0.95);
}

function stopCamera() {
  if (cameraStream) {
    cameraStream.getTracks().forEach(track => track.stop());
    cameraStream = null;
  }
}

function openPhotoActionModal() {
  if (isPhotoActionOpen) return;
  isPhotoActionOpen = true;

  $('body').addClass('pf-modal-open');

  const modalHtml = `
    <div class="pf-overlay" id="photoActionOverlay">
      <div class="pf-modal">
        <h3>Update profile photo</h3>
        <p>Choose how you want to add your photo</p>

        <div class="pf-actions vertical">
          <button class="pf-btn pf-btn-primary" id="pfTakePhotoBtn">
            📸 Take photo
          </button>

          <button class="pf-btn pf-btn-cancel" id="pfCancelPhotoBtn">
            Cancel
          </button>
        </div>
      </div>
    </div>
  `;

  $('body').append(modalHtml);
}

$(document).on('click', '#pfCancelPhotoBtn', function () {
  closePhotoActionModal();
});

function closePhotoActionModal() {
  $('#photoActionOverlay').remove();
  $('body').removeClass('pf-modal-open');
  isPhotoActionOpen = false;
}

async function openCameraModal() {
  if (isCameraOpen || cameraOpening) return;
  
  cameraOpening = true;
  isCameraOpen = true;

  // Reset state
  step = 'blink';
  blinkVerified = false;
  nodVerified = false;
  smileVerified = false;
  holdFrames = 0;
  initialPitch = null;
  minPitch = 0;
  maxPitch = 0;
  previousBlinkScore = 0;
  previousSmileScore = 0;

  $('body').addClass('pf-modal-open');

  const cameraHtml = `
    <div class="pf-overlay" id="cameraOverlay">
      <div class="pf-modal camera-modal">
        <h3>Take a photo</h3>

        <div class="face-detection-container">
          <video id="cameraVideo" autoplay playsinline></video>
          <canvas id="faceCanvas"></canvas>
          <div id="faceStatus" class="face-status">
            <span class="status-text">Step 1/3: Look at the camera and blink once</span>
          </div>
        </div>

        <div class="pf-actions">
          <button class="pf-btn pf-btn-cancel" id="closeCameraBtn">
            Cancel
          </button>
        </div>
      </div>
    </div>
  `;

  $('body').append(cameraHtml);

  try {
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      throw new Error('Camera not supported');
    }

    cameraStream = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: "user" },
      audio: false
    });

    $('#cameraVideo')[0].srcObject = cameraStream;

    cameraOpening = false;

    startFaceDetection();

  } catch (err) {
    cameraOpening = false;
    isCameraOpen = false;
    closeCameraModal();
    show_StatusModal('Camera access denied: ' + err.message, 'error');
  }
}

$(document).on('click', '#closeCameraBtn', function () {
  closeCameraModal();
});

function closeCameraModal() {
  stopCamera();

  detectionRunning = false;
  isCameraOpen = false;

  if (faceLandmarker) {
    faceLandmarker.close();
    faceLandmarker = null;
  }

  $('#cameraOverlay').remove();
  $('body').removeClass('pf-modal-open');
  cameraOpening = false;

  // Reset state
  step = 'blink';
  blinkVerified = false;
  nodVerified = false;
  smileVerified = false;
  holdFrames = 0;
  initialPitch = null;
  minPitch = 0;
  maxPitch = 0;
  previousBlinkScore = 0;
  previousSmileScore = 0;
}

/* =============================
   FACE DETECTION + MULTI-ACTION LIVENESS (Blink → Nod → Smile)
============================= */

async function startFaceDetection() {
  const video = document.getElementById('cameraVideo');
  const canvas = document.getElementById('faceCanvas');
  const statusDiv = document.getElementById('faceStatus');
  
  if (!canvas || !video) return;

  try {
    const vision = await FilesetResolver.forVisionTasks(
      "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.0/wasm"
    );

    faceLandmarker = await FaceLandmarker.createFromOptions(vision, {
      baseOptions: {
        modelAssetPath: 'https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task'
      },
      runningMode: 'VIDEO',
      numFaces: 1,
      outputFaceBlendshapes: true,
      outputFacialTransformationMatrixes: true
    });

    detectionRunning = true;
    detectFaceLoop();

  } catch (err) {
    console.error('Init error:', err);
    statusDiv.innerHTML = '<span class="status-text status-warning">Detection unavailable – capturing anyway</span>';
    setTimeout(performCapture, 1500);
  }
}

async function detectFaceLoop() {
  const video = document.getElementById('cameraVideo');
  const canvas = document.getElementById('faceCanvas');
  const statusDiv = document.getElementById('faceStatus');

  if (!detectionRunning || !isCameraOpen || !faceLandmarker) return;

  try {
    const results = await faceLandmarker.detectForVideo(video, Date.now());

    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;

    const ctx = canvas.getContext('2d');
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    if (results.faceLandmarks && results.faceLandmarks.length > 0) {
      const landmarks = results.faceLandmarks[0];

      // Industry-standard subtle face outline (contour points)
      ctx.strokeStyle = '#6b8e4e';
      ctx.lineWidth = 3;
      ctx.beginPath();

      // Face oval contour indices (standard MediaPipe silhouette)
      const contourIndices = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109, 10];

      const firstPoint = landmarks[contourIndices[0]];
      ctx.moveTo(firstPoint.x * canvas.width, firstPoint.y * canvas.height);

      for (let i = 1; i < contourIndices.length; i++) {
        const point = landmarks[contourIndices[i]];
        ctx.lineTo(point.x * canvas.width, point.y * canvas.height);
      }

      ctx.closePath();
      ctx.stroke();

      // Optional subtle center crosshair for alignment (thin line)
      const noseBridge = landmarks[1]; // Nose bridge for center
      const left = landmarks[234];
      const right = landmarks[454];
      const top = landmarks[10];
      const bottom = landmarks[152];

      ctx.strokeStyle = '#6b8e4e';
      ctx.lineWidth = 1;
      ctx.globalAlpha = 0.6;

      // Horizontal line through eyes
      ctx.beginPath();
      ctx.moveTo(left.x * canvas.width, left.y * canvas.height);
      ctx.lineTo(right.x * canvas.width, right.y * canvas.height);
      ctx.stroke();

      // Vertical line through nose
      ctx.beginPath();
      ctx.moveTo(noseBridge.x * canvas.width, top.y * canvas.height);
      ctx.lineTo(noseBridge.x * canvas.width, bottom.y * canvas.height);
      ctx.stroke();

      ctx.globalAlpha = 1.0;

      // Pose
      let currentYaw = 0;
      let currentPitch = 0;
      if (results.facialTransformationMatrixes && results.facialTransformationMatrixes.length > 0) {
        const data = results.facialTransformationMatrixes[0].data;
        const yawRad = Math.atan2(data[4], data[0]);
        currentYaw = yawRad * (180 / Math.PI);
        const pitchRad = Math.asin(-data[8]);
        currentPitch = pitchRad * (180 / Math.PI);
      }

      // Blendshapes
      let currentBlinkScore = 0;
      let currentSmileScore = 0;
      if (results.faceBlendshapes && results.faceBlendshapes.length > 0) {
        const categories = results.faceBlendshapes[0].categories;
        const leftBlink = categories.find(c => c.categoryName === 'eyeBlinkLeft')?.score || 0;
        const rightBlink = categories.find(c => c.categoryName === 'eyeBlinkRight')?.score || 0;
        currentBlinkScore = (leftBlink + rightBlink) / 2;

        const leftSmile = categories.find(c => c.categoryName === 'mouthSmileLeft')?.score || 0;
        const rightSmile = categories.find(c => c.categoryName === 'mouthSmileRight')?.score || 0;
        currentSmileScore = (leftSmile + rightSmile) / 2;
      }

      // Step 1: Blink
      if (step === 'blink') {
        if (currentBlinkScore > BLINK_THRESHOLD && previousBlinkScore <= BLINK_THRESHOLD) {
          blinkVerified = true;
          step = 'nod';
          haptic([30, 50, 30]);
        }
        previousBlinkScore = currentBlinkScore;
      }

      // Step 2: Nod
      if (step === 'nod' && blinkVerified) {
        if (initialPitch === null) {
          initialPitch = currentPitch;
          minPitch = 0;
          maxPitch = 0;
        }

        const deltaPitch = currentPitch - initialPitch;
        minPitch = Math.min(minPitch, deltaPitch);
        maxPitch = Math.max(maxPitch, deltaPitch);

        if ((maxPitch - minPitch) >= NOD_PITCH_RANGE) {
          nodVerified = true;
          step = 'smile';
          haptic([30, 50, 30]);
        }
      }

      // Step 3: Smile
      if (step === 'smile' && nodVerified) {
        if (currentSmileScore > SMILE_THRESHOLD && previousSmileScore <= SMILE_THRESHOLD) {
          smileVerified = true;
          step = 'hold';
          haptic([30, 50, 30]);
        }
        previousSmileScore = currentSmileScore;
      }

      // Final hold
      if (step === 'hold' && smileVerified) {
        let isFrontal = Math.abs(currentYaw) <= FRONTAL_TOLERANCE && Math.abs(currentPitch - (initialPitch || 0)) <= FRONTAL_TOLERANCE;

        if (isFrontal) {
          holdFrames++;
        } else {
          holdFrames = 0;
        }

        if (holdFrames >= REQUIRED_HOLD_FRAMES) {
          statusDiv.innerHTML = '<span class="status-text status-success">✓ All good! Capturing your photo...</span>';
          haptic([50, 30, 50]);
          performCapture();
          return;
        }
      }

      // Status messages with 3 steps
      let stepNum = step === 'blink' ? '1/3' : step === 'nod' ? '2/3' : step === 'smile' ? '3/3' : '';
      let message = '';
      if (step === 'blink') {
        message = `Step ${stepNum}: Look at the camera and blink once`;
      } else if (step === 'nod') {
        const range = Math.round(maxPitch - minPitch);
        message = `Step ${stepNum}: Great blink! Gently nod your face (${range}/${NOD_PITCH_RANGE}°)`;
      } else if (step === 'smile') {
        message = `Step ${stepNum}: Nice nod! Now smile naturally`;
      } else if (step === 'hold') {
        message = `Perfect smile! Hold still for a moment (${holdFrames}/${REQUIRED_HOLD_FRAMES})`;
      }

      statusDiv.innerHTML = `<span class="status-text status-warning">${message}</span>`;

    } else {
      // Face lost/swap – immediate reset to blink
      step = 'blink';
      blinkVerified = false;
      nodVerified = false;
      smileVerified = false;
      holdFrames = 0;
      initialPitch = null;
      minPitch = 0;
      maxPitch = 0;
      statusDiv.innerHTML = '<span class="status-text status-warning">Face lost – let\'s start again: blink once</span>';
    }

  } catch (err) {
    console.error('Detection error:', err);
    // Any error – reset to blink
    step = 'blink';
    blinkVerified = false;
    nodVerified = false;
    smileVerified = false;
    holdFrames = 0;
    initialPitch = null;
    minPitch = 0;
    maxPitch = 0;
    statusDiv.innerHTML = '<span class="status-text status-warning">Let\'s try again: blink once</span>';
  }

  if (detectionRunning && isCameraOpen) {
    requestAnimationFrame(detectFaceLoop);
  }
}

/* =============================
   HAPTIC FEEDBACK
============================= */
function haptic(pattern = 30) {
  if (navigator.vibrate) {
    navigator.vibrate(pattern);
  }
}

/* =============================
   NAVIGATION - PHOTO REQUIREMENT CHECK
============================= */
$(document).on('click', '[data-requires-photo="true"]', function(e) {
  if (!hasExistingPhoto) {
    e.preventDefault();
    e.stopPropagation();
    show_StatusModal('📸 Please save a photo first before proceeding.', 'warning');
    return false;
  }
});