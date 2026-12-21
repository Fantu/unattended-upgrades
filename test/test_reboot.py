#!/usr/bin/python3

import datetime
import logging
import os
import sys
import types
import unittest
import subprocess
from unittest.mock import patch

import apt_pkg

import unattended_upgrade
from test.test_base import TestBase


class RebootTestCase(TestBase):

    def setUp(self):
        TestBase.setUp(self)
        # create reboot required file
        REBOOT_REQUIRED_FILE = os.path.join(self.tempdir, "reboot-required")
        with open(REBOOT_REQUIRED_FILE, "w"):
            pass
        self.reboot_required_file = unattended_upgrade.REBOOT_REQUIRED_FILE
        unattended_upgrade.REBOOT_REQUIRED_FILE = REBOOT_REQUIRED_FILE
        # enable automatic-reboot
        apt_pkg.config.set("Unattended-Upgrade::Automatic-Reboot", "1")
        apt_pkg.config.set(
            "Unattended-Upgrade::Automatic-Reboot-WithUsers", "1")

    def tearDown(self):
        unattended_upgrade.REBOOT_REQUIRED_FILE = self.reboot_required_file

    @patch("subprocess.check_output")
    def test_no_reboot_done_because_no_stamp(self, mock_call):
        unattended_upgrade.REBOOT_REQUIRED_FILE = "/no/such/file/or/directory"
        unattended_upgrade.reboot_if_requested_and_needed()
        self.assertEqual(mock_call.called, False)

    @patch("subprocess.check_output")
    def test_no_reboot_done_because_no_option(self, mock_call):
        apt_pkg.config.set("Unattended-Upgrade::Automatic-Reboot", "0")
        unattended_upgrade.reboot_if_requested_and_needed()
        self.assertEqual(mock_call.called, False)

    @patch("subprocess.check_output", return_value="some shutdown msg")
    @patch("unattended_upgrade.logged_in_users", return_value=(set(), set()))
    def test_reboot_now(self, mock_user, mock_call):
        apt_pkg.config.set("Unattended-Upgrade::Automatic-Reboot-Time", "now")
        unattended_upgrade.reboot_if_requested_and_needed()
        mock_call.assert_called_with(["/sbin/shutdown", "-r", "now"],
                                     stderr=subprocess.STDOUT)

    @patch("subprocess.check_output", return_value="some shutdown msg")
    @patch("unattended_upgrade.logged_in_users", return_value=(set(), set()))
    def test_reboot_time(self, mock_users, mock_call):
        apt_pkg.config.set(
            "Unattended-Upgrade::Automatic-Reboot-Time", "03:00")
        unattended_upgrade.reboot_if_requested_and_needed()
        mock_call.assert_called_with(["/sbin/shutdown", "-r", "03:00"],
                                     stderr=subprocess.STDOUT)

    @patch("subprocess.check_output", return_value="some shutdown msg")
    @patch("unattended_upgrade.logged_in_users", return_value=(set(), set()))
    def test_reboot_withoutusers(self, mock_users, mock_call):
        """Ensure that a reboot happens when no users are logged in"""
        apt_pkg.config.set(
            "Unattended-Upgrade::Automatic-Reboot-WithUsers", "0")
        apt_pkg.config.set(
            "Unattended-Upgrade::Automatic-Reboot-Time", "04:00")
        # some pgm that always output nothing
        unattended_upgrade.reboot_if_requested_and_needed()
        mock_call.assert_called_with(["/sbin/shutdown", "-r", "04:00"],
                                     stderr=subprocess.STDOUT)

    @patch("subprocess.check_output")
    @patch("unattended_upgrade.logged_in_users", return_value=({'user'}, set()))
    def test_reboot_withusers(self, mock_users, mock_call):
        """Ensure that a reboot does not happen if a user is logged in"""
        apt_pkg.config.set(
            "Unattended-Upgrade::Automatic-Reboot-WithUsers", "0")
        apt_pkg.config.set(
            "Unattended-Upgrade::Automatic-Reboot-WithSystemUsers", "1")
        # some pgm that always output a word
        unattended_upgrade.reboot_if_requested_and_needed()
        self.assertEqual(
            mock_call.called, False,
            "Called '%s' when nothing should have "
            "happen" % mock_call.call_args_list)

    @patch("subprocess.check_output")
    @patch("unattended_upgrade.logged_in_users",
           return_value=({'sysuser'}, {'sysuser'}))
    def test_reboot_withsysusers(self, mock_users, mock_call):
        """Ensure that a reboot does not happen if a system user is logged in"""
        apt_pkg.config.set(
            "Unattended-Upgrade::Automatic-Reboot-WithUsers", "0")
        apt_pkg.config.set(
            "Unattended-Upgrade::Automatic-Reboot-WithSystemUsers", "0")
        # some pgm that always output a word
        unattended_upgrade.reboot_if_requested_and_needed()
        self.assertEqual(
            mock_call.called, False,
            "Called '%s' when nothing should have "
            "happen" % mock_call.call_args_list)

    @patch("subprocess.check_output", return_value="some shutdown msg")
    @patch("unattended_upgrade.logged_in_users",
           return_value=({'sysuser'}, {'sysuser'}))
    def test_reboot_withonlysysusers(self, mock_users, mock_call):
        """Ensure that a reboot happens when only system users are logged in"""
        apt_pkg.config.set(
            "Unattended-Upgrade::Automatic-Reboot-WithUsers", "0")
        apt_pkg.config.set(
            "Unattended-Upgrade::Automatic-Reboot-WithSystemUsers", "1")
        apt_pkg.config.set(
            "Unattended-Upgrade::Automatic-Reboot-Time", "05:00")
        # some pgm that always output nothing
        unattended_upgrade.reboot_if_requested_and_needed()
        mock_call.assert_called_with(["/sbin/shutdown", "-r", "05:00"],
                                     stderr=subprocess.STDOUT)

    @patch("subprocess.check_output")
    @patch("unattended_upgrade.logged_in_users",
           return_value=({'sysuser', 'user'}, {'sysuser'}))
    def test_reboot_withallusers(self, mock_users, mock_call):
        """Ensure that a reboot does not happen if a user is logged in"""
        apt_pkg.config.set(
            "Unattended-Upgrade::Automatic-Reboot-WithUsers", "0")
        apt_pkg.config.set(
            "Unattended-Upgrade::Automatic-Reboot-WithSystemUsers", "1")
        # some pgm that always output a word
        unattended_upgrade.reboot_if_requested_and_needed()
        self.assertEqual(
            mock_call.called, False,
            "Called '%s' when nothing should have "
            "happen" % mock_call.call_args_list)

    @patch("subprocess.check_output")
    @patch("unattended_upgrade.logged_in_users",
           return_value=({'greeter', 'user'}, {'greeter'}))
    def test_reboot_greeter(self, mock_users, mock_call):
        """Ensure that a reboot does not happen if a user is logged in"""
        apt_pkg.config.set(
            "Unattended-Upgrade::Automatic-Reboot-WithUsers", "0")
        apt_pkg.config.set(
            "Unattended-Upgrade::Automatic-Reboot-WithSystemUsers", "0")
        apt_pkg.config.set(
            "Unattended-Upgrade::Automatic-Reboot-IgnoredUsers",
            "greeter,greeter2")
        # some pgm that always output a word
        unattended_upgrade.reboot_if_requested_and_needed()
        self.assertEqual(
            mock_call.called, False,
            "Called '%s' when nothing should have "
            "happen" % mock_call.call_args_list)

    @patch("subprocess.check_output", return_value="some shutdown msg")
    @patch("unattended_upgrade.logged_in_users",
           return_value=({'greeter'}, {'greeter'}))
    def test_reboot_withonlysysusers_noblock(self, mock_users, mock_call):
        """Ensure that a reboot happens when only system users are logged in"""
        apt_pkg.config.set(
            "Unattended-Upgrade::Automatic-Reboot-WithUsers", "0")
        apt_pkg.config.set(
            "Unattended-Upgrade::Automatic-Reboot-WithSystemUsers", "0")
        apt_pkg.config.set(
            "Unattended-Upgrade::Automatic-Reboot-IgnoredUsers",
            "greeter,greeter2")
        apt_pkg.config.set(
            "Unattended-Upgrade::Automatic-Reboot-Time", "06:00")
        # some pgm that always output nothing
        unattended_upgrade.reboot_if_requested_and_needed()
        mock_call.assert_called_with(["/sbin/shutdown", "-r", "06:00"],
                                     stderr=subprocess.STDOUT)

    @patch("subprocess.call")
    @patch("unattended_upgrade.logind_logged_in_users", return_value=None)
    def test_logged_in_users(self, mock_logind, mock_call):
        # some pgm that always output a word
        unattended_upgrade.USERS = ["/bin/date", "+%Y %Y %Y"]
        allusers, sysusers = unattended_upgrade.logged_in_users()
        today = datetime.date.today()
        self.assertEqual(allusers, set([today.strftime("%Y")]))

    @patch("unattended_upgrade.USERS", ["/bin/echo", "alice alice"])
    @patch("unattended_upgrade.logind_logged_in_users",
           return_value={"bob", "lightdm"})
    def test_logged_in_users_adds_logind(self, mock_logind):
        uids = {"alice": 1000, "bob": 1001, "lightdm": 120}
        with patch("pwd.getpwnam", side_effect=lambda n:
                   types.SimpleNamespace(pw_uid=uids[n])):
            # with utmp "users" is enough, logind is not asked
            with patch("unattended_upgrade.UTMP_FILE", self.tempdir):
                allusers, sysusers = unattended_upgrade.logged_in_users()
            self.assertEqual(allusers, {"alice"})
            mock_logind.assert_not_called()
            # without utmp the logind sessions are added
            with patch("unattended_upgrade.UTMP_FILE",
                       os.path.join(self.tempdir, "no-utmp")):
                allusers, sysusers = unattended_upgrade.logged_in_users()
        self.assertEqual(allusers, {"alice", "bob", "lightdm"})
        self.assertEqual(sysusers, {"lightdm"})

    @patch("unattended_upgrade.USERS", "/nonexistent/users")
    def test_logged_in_users_failing_users(self):
        with patch("unattended_upgrade.logind_logged_in_users",
                   return_value={"bob"}):
            with self.assertLogs(level="WARNING"):
                allusers, sysusers = unattended_upgrade.logged_in_users()
        self.assertEqual(allusers, {"bob"})
        # nothing known about the users: fail as before
        with patch("unattended_upgrade.logind_logged_in_users",
                   return_value=None):
            with self.assertRaises(FileNotFoundError):
                unattended_upgrade.logged_in_users()

    def test_logind_logged_in_users(self):
        sessions = {
            # graphical login
            "1": ("alice", "seat0", {"Class": "user", "State": "active",
                                     "TTY": "", "Type": "x11"}),
            # systemd --user of alice
            "2": ("alice", "", {"Class": "manager", "State": "active",
                                "TTY": "", "Type": "unspecified"}),
            # ssh: a "tty" session without a tty
            "3": ("bob", "", {"Class": "user", "State": "online",
                              "TTY": "", "Type": "tty"}),
            # console login
            "4": ("root", "", {"Class": "user-early", "State": "active",
                               "TTY": "tty1", "Type": "tty"}),
            # display manager greeter
            "5": ("lightdm", "seat0", {"Class": "greeter",
                                       "State": "online", "TTY": "",
                                       "Type": "x11"}),
            # ssh session of a user who logged out, processes left behind
            "6": ("carol", "", {"Class": "user", "State": "closing",
                                "TTY": "", "Type": "tty"}),
            # neither seat nor tty
            "7": ("dave", "", {"Class": "user", "State": "online",
                               "TTY": "", "Type": "unspecified"}),
        }
        with patch.dict(sys.modules, {"dbus": make_fake_dbus(sessions)}):
            self.assertEqual(unattended_upgrade.logind_logged_in_users(),
                             {"alice", "bob", "root"})
        with patch.dict(sys.modules,
                        {"dbus": make_fake_dbus(sessions, no_bus=True)}):
            self.assertIsNone(unattended_upgrade.logind_logged_in_users())
        with patch.dict(sys.modules, {"dbus": None}):
            self.assertIsNone(unattended_upgrade.logind_logged_in_users())


def make_fake_dbus(sessions, no_bus=False):
    """ a dbus module that answers the logind calls with the given
        {id: (user, seat, session properties)}
    """
    class DBusException(Exception):
        pass

    class Bus:
        def get_object(self, name, path, introspect=True):
            return path

    def SystemBus():
        if no_bus:
            raise DBusException("no system bus")
        return Bus()

    class Interface:
        def __init__(self, path, iface):
            self.path = path

        def ListSessions(self, timeout):
            return [(sid, 1000, user, seat, "/session/" + sid)
                    for sid, (user, seat, _) in sessions.items()]

        def GetAll(self, iface, timeout):
            return sessions[self.path.rsplit("/", 1)[1]][2]

    fake = types.ModuleType("dbus")
    fake.exceptions = types.SimpleNamespace(DBusException=DBusException)
    fake.PROPERTIES_IFACE = "org.freedesktop.DBus.Properties"
    fake.SystemBus = SystemBus
    fake.Interface = Interface
    return fake


if __name__ == "__main__":
    logging.basicConfig(level=logging.DEBUG)
    unittest.main()
