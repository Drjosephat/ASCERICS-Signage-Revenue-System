import cv2

aruco_dict = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
marker_img = cv2.aruco.generateImageMarker(aruco_dict, 0, 600)
cv2.imwrite("aruco_10cm_calibration_card.png", marker_img)
# Print this image at exact 10cm x 10cm size and laminate it for agents!
