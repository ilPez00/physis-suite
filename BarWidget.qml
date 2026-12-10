import QtQuick
import qs.Commons
import qs.Ui

// Physis Suite: a bar entry point, not a second UI. The dashboard is a terminal
// (physis-suite tui), which keeps the plugin small and makes the same commands
// available to the Omalauncher widgets and to the read-only LAN bridge.
//
// Left click  — open the terminal dashboard.
// Right click — quick menu.
BarWidget {
  id: root
  moduleName: "io.github.ilpez00.physis"

  implicitWidth: button.implicitWidth + 12
  implicitHeight: button.implicitHeight

  property bool popupOpen: false

  function closePopup() {
    popupOpen = false
  }

  BarIconButton {
    id: button
    anchors.fill: parent
    bar: root.bar
    text: "Physis"
    tooltipText: "Physis Suite — left: dashboard · right: quick menu"
    onPressed: function(b) {
      if (!root.bar) return
      if (b === Qt.LeftButton)
        root.bar.run("bash -lc 'physis-suite open-tui'")
      else if (b === Qt.RightButton)
        root.popupOpen = !root.popupOpen
    }
  }

  PopupCard {
    id: popup
    anchorItem: button
    bar: root.bar
    owner: root
    open: root.popupOpen
    contentWidth: popup.fittedContentWidth(Style.space(320))
    contentHeight: popup.fittedContentHeight(column.implicitHeight)

    Column {
      id: column
      anchors.fill: parent
      spacing: Style.space(8)

      Text {
        text: "Physis Suite"
        color: root.bar.foreground
        font.family: root.bar.fontFamily
        font.pixelSize: Style.font.subtitle
        font.bold: true
        width: parent.width
      }

      Text {
        text: "Read-only data from the desktop. Left click opens the dashboard."
        color: Qt.darker(root.bar.foreground, 1.45)
        font.family: root.bar.fontFamily
        font.pixelSize: Style.font.caption
        wrapMode: Text.WordWrap
        width: parent.width
        height: implicitHeight
      }

      Button {
        width: parent.width
        iconText: "Open dashboard"
        foreground: root.bar.foreground
        horizontalPadding: Style.spacing.controlPaddingX
        verticalPadding: Style.spacing.controlPaddingY
        onClicked: {
          root.closePopup()
          root.bar.run("bash -lc 'physis-suite open-tui'")
        }
      }

      Button {
        width: parent.width
        iconText: "Notify status"
        foreground: root.bar.foreground
        horizontalPadding: Style.spacing.controlPaddingX
        verticalPadding: Style.spacing.controlPaddingY
        onClicked: {
          root.closePopup()
          root.bar.run("bash -lc 'physis-suite notify'")
        }
      }

      Button {
        width: parent.width
        iconText: "Export world"
        foreground: root.bar.foreground
        horizontalPadding: Style.spacing.controlPaddingX
        verticalPadding: Style.spacing.controlPaddingY
        onClicked: {
          root.closePopup()
          root.bar.run("bash -lc 'physis-suite world --open'")
        }
      }

      Button {
        width: parent.width
        iconText: "Close"
        foreground: root.bar.foreground
        horizontalPadding: Style.spacing.controlPaddingX
        verticalPadding: Style.spacing.controlPaddingY
        onClicked: root.closePopup()
      }
    }
  }
}