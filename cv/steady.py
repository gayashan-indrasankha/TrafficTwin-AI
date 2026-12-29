"""Undo small camera movements, so a counting line stays on the same piece of road in a handheld clip."""

import cv2
import numpy as np


class CameraMotionError(RuntimeError):
    """The frame could not be matched with the reference frame."""


class Steadier:
    """Finds how each frame moved compared with one reference frame of the same clip.

    Buildings, poles and road markings give most of the matched points. RANSAC drops points on moving vehicles.
    """

    def __init__(self, reference: np.ndarray, *, scale: float = 0.5, min_matches: int = 40):
        self.scale = scale
        self.min_matches = min_matches
        self._orb = cv2.ORB_create(nfeatures=3000)
        self._matcher = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
        self._points, self._features = self._describe(reference)
        if self._features is None or len(self._points) < min_matches:
            raise CameraMotionError("The reference frame has too little detail")

    def _describe(self, frame):
        small = cv2.resize(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), None, fx=self.scale, fy=self.scale)
        points, features = self._orb.detectAndCompute(small, None)
        return np.float32([p.pt for p in points]) / self.scale, features

    def to_reference(self, frame: np.ndarray) -> np.ndarray:
        """Return the 2x3 matrix (shift, turn and zoom) that moves this frame's pixels onto the reference frame."""
        points, features = self._describe(frame)
        if features is None or len(points) < self.min_matches:
            raise CameraMotionError("The frame has too little detail")
        matches = self._matcher.match(features, self._features)
        if len(matches) >= self.min_matches:
            source = points[[m.queryIdx for m in matches]]
            target = self._points[[m.trainIdx for m in matches]]
            cv2.setRNGSeed(42)
            matrix, inliers = cv2.estimateAffinePartial2D(
                source, target, method=cv2.RANSAC, ransacReprojThreshold=3.0, maxIters=2000, confidence=0.995
            )
            if matrix is not None and int(inliers.sum()) >= self.min_matches:
                return matrix
        raise CameraMotionError("The frame does not match the reference frame")


def move(matrix: np.ndarray, points) -> np.ndarray:
    """Apply a 2x3 matrix to N points."""
    points = np.asarray(points, dtype=float).reshape(-1, 2)
    return points @ matrix[:, :2].T + matrix[:, 2]
