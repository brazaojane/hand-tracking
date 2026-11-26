FINGER_JOINTS = ((8, 6), (12, 10), (16, 14), (20, 18))


def count_fingers(landmarks, handedness):
    """Count raised fingers in the original mirrored image coordinates."""
    tip_x, joint_x = landmarks[4].x, landmarks[3].x
    thumb = tip_x < joint_x if handedness == "Right" else tip_x > joint_x
    fingers = sum(landmarks[tip].y < landmarks[joint].y for tip, joint in FINGER_JOINTS)
    return int(thumb) + fingers
