from dataclasses import dataclass

import cv2
import mediapipe as mp

from core.finger_counter import count_fingers


@dataclass(frozen=True)
class HandCounts:
    hands: int
    left: int
    right: int

    @property
    def total(self):
        return self.left + self.right


class HandTracker:
    def __enter__(self):
        self._api = mp.solutions.hands
        self._hands = self._api.Hands(
            max_num_hands=2,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5,
        )
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self._hands.close()

    def process(self, frame, draw_landmarks):
        mirrored = cv2.flip(frame, 1)
        rgb = cv2.cvtColor(mirrored, cv2.COLOR_BGR2RGB)
        rgb.flags.writeable = False
        results = self._hands.process(rgb)
        rgb.flags.writeable = True

        counts = {"Left": 0, "Right": 0}
        hands = 0
        for landmarks, handedness in zip(
            results.multi_hand_landmarks or (), results.multi_handedness or ()
        ):
            label = handedness.classification[0].label
            counts[label] += count_fingers(landmarks.landmark, label)
            hands += 1
            if draw_landmarks:
                mp.solutions.drawing_utils.draw_landmarks(
                    rgb, landmarks, self._api.HAND_CONNECTIONS
                )

        return rgb, HandCounts(hands, counts["Left"], counts["Right"])
