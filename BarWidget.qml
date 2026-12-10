import QtQuick
import qs.Commons
import qs.Ui

// Physis Suite: a bar entry point, not a second UI. The dashboard is a terminal
// (physis-suite tui), which keeps the plugin small and makes the same commands
// available to the Omalauncher widgets and to the read-only LAN bridge.
//
// Left click  — open the terminal dashboard.
// Right click — status summary as a desktop notification.
BarWidget {
  id: root
  moduleName: "io.github.ilpez00.physis"

  implicitWidth: button.implicitWidth + 12
  implicitHeight: button.implicitHeight

  Component.onCompleted: console.log("PHYSYS_LOADED", button.width, button.height, implicitWidth, implicitHeight, bar ? bar.x : -1)

  BarIconButton {
    id: button
    anchors.fill: parent
    bar: root.bar
    text: "Physis"
    tooltipText: "Physis Suite — left: dashboard · right: status"
    onPressed: function(b) {
      if (!root.bar) return
      if (b === Qt.LeftButton)
        root.bar.run("bash -lc 'physis-suite open-tui'")
      else if (b === Qt.RightButton)
        root.bar.run("bash -lc 'physis-suite notify'")
    }
  }
}