# Install script for directory: /home/melisa/BLE/simplelink-lowpower-f3-sdk/source/ti/utils/json

# Set the install prefix
if(NOT DEFINED CMAKE_INSTALL_PREFIX)
  set(CMAKE_INSTALL_PREFIX "/home/melisa/BLE/simplelink-lowpower-f3-sdk")
endif()
string(REGEX REPLACE "/$" "" CMAKE_INSTALL_PREFIX "${CMAKE_INSTALL_PREFIX}")

# Set the install configuration name.
if(NOT DEFINED CMAKE_INSTALL_CONFIG_NAME)
  if(BUILD_TYPE)
    string(REGEX REPLACE "^[^A-Za-z0-9_]+" ""
           CMAKE_INSTALL_CONFIG_NAME "${BUILD_TYPE}")
  else()
    set(CMAKE_INSTALL_CONFIG_NAME "Release")
  endif()
  message(STATUS "Install configuration: \"${CMAKE_INSTALL_CONFIG_NAME}\"")
endif()

# Set the component getting installed.
if(NOT CMAKE_INSTALL_COMPONENT)
  if(COMPONENT)
    message(STATUS "Install component: \"${COMPONENT}\"")
    set(CMAKE_INSTALL_COMPONENT "${COMPONENT}")
  else()
    set(CMAKE_INSTALL_COMPONENT)
  endif()
endif()

# Is this installation the result of a crosscompile?
if(NOT DEFINED CMAKE_CROSSCOMPILING)
  set(CMAKE_CROSSCOMPILING "TRUE")
endif()

# Set default install directory permissions.
if(NOT DEFINED CMAKE_OBJDUMP)
  set(CMAKE_OBJDUMP "/usr/bin/objdump")
endif()

if(CMAKE_INSTALL_COMPONENT STREQUAL "Unspecified" OR NOT CMAKE_INSTALL_COMPONENT)
  file(INSTALL DESTINATION "${CMAKE_INSTALL_PREFIX}/source/ti/utils/json/lib/ticlang/m0p" TYPE STATIC_LIBRARY FILES "/home/melisa/BLE/simplelink-lowpower-f3-sdk/build/ticlang/source/ti/utils/json/lib/ticlang/m0p/json_release/json_release.a")
endif()

if(CMAKE_INSTALL_COMPONENT STREQUAL "Unspecified" OR NOT CMAKE_INSTALL_COMPONENT)
  include("/home/melisa/BLE/simplelink-lowpower-f3-sdk/build/ticlang/source/ti/utils/json/CMakeFiles/json_m0p.dir/install-cxx-module-bmi-Release.cmake" OPTIONAL)
endif()

if(CMAKE_INSTALL_COMPONENT STREQUAL "Unspecified" OR NOT CMAKE_INSTALL_COMPONENT)
  if(EXISTS "$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/source/cmake/components/ticlang/TiUtilsJsonM0PTargets.cmake")
    file(DIFFERENT _cmake_export_file_changed FILES
         "$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/source/cmake/components/ticlang/TiUtilsJsonM0PTargets.cmake"
         "/home/melisa/BLE/simplelink-lowpower-f3-sdk/build/ticlang/source/ti/utils/json/CMakeFiles/Export/5fa65ba26223351ed653e81e57558549/TiUtilsJsonM0PTargets.cmake")
    if(_cmake_export_file_changed)
      file(GLOB _cmake_old_config_files "$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/source/cmake/components/ticlang/TiUtilsJsonM0PTargets-*.cmake")
      if(_cmake_old_config_files)
        string(REPLACE ";" ", " _cmake_old_config_files_text "${_cmake_old_config_files}")
        message(STATUS "Old export file \"$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/source/cmake/components/ticlang/TiUtilsJsonM0PTargets.cmake\" will be replaced.  Removing files [${_cmake_old_config_files_text}].")
        unset(_cmake_old_config_files_text)
        file(REMOVE ${_cmake_old_config_files})
      endif()
      unset(_cmake_old_config_files)
    endif()
    unset(_cmake_export_file_changed)
  endif()
  file(INSTALL DESTINATION "${CMAKE_INSTALL_PREFIX}/source/cmake/components/ticlang" TYPE FILE FILES "/home/melisa/BLE/simplelink-lowpower-f3-sdk/build/ticlang/source/ti/utils/json/CMakeFiles/Export/5fa65ba26223351ed653e81e57558549/TiUtilsJsonM0PTargets.cmake")
  if(CMAKE_INSTALL_CONFIG_NAME MATCHES "^([Rr][Ee][Ll][Ee][Aa][Ss][Ee])$")
    file(INSTALL DESTINATION "${CMAKE_INSTALL_PREFIX}/source/cmake/components/ticlang" TYPE FILE FILES "/home/melisa/BLE/simplelink-lowpower-f3-sdk/build/ticlang/source/ti/utils/json/CMakeFiles/Export/5fa65ba26223351ed653e81e57558549/TiUtilsJsonM0PTargets-release.cmake")
  endif()
endif()

if(CMAKE_INSTALL_COMPONENT STREQUAL "Unspecified" OR NOT CMAKE_INSTALL_COMPONENT)
  file(INSTALL DESTINATION "${CMAKE_INSTALL_PREFIX}/source/ti/utils/json/lib/ticlang/m4" TYPE STATIC_LIBRARY FILES "/home/melisa/BLE/simplelink-lowpower-f3-sdk/build/ticlang/source/ti/utils/json/lib/ticlang/m4/json_release/json_release.a")
endif()

if(CMAKE_INSTALL_COMPONENT STREQUAL "Unspecified" OR NOT CMAKE_INSTALL_COMPONENT)
  include("/home/melisa/BLE/simplelink-lowpower-f3-sdk/build/ticlang/source/ti/utils/json/CMakeFiles/json_m4.dir/install-cxx-module-bmi-Release.cmake" OPTIONAL)
endif()

if(CMAKE_INSTALL_COMPONENT STREQUAL "Unspecified" OR NOT CMAKE_INSTALL_COMPONENT)
  if(EXISTS "$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/source/cmake/components/ticlang/TiUtilsJsonM4Targets.cmake")
    file(DIFFERENT _cmake_export_file_changed FILES
         "$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/source/cmake/components/ticlang/TiUtilsJsonM4Targets.cmake"
         "/home/melisa/BLE/simplelink-lowpower-f3-sdk/build/ticlang/source/ti/utils/json/CMakeFiles/Export/5fa65ba26223351ed653e81e57558549/TiUtilsJsonM4Targets.cmake")
    if(_cmake_export_file_changed)
      file(GLOB _cmake_old_config_files "$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/source/cmake/components/ticlang/TiUtilsJsonM4Targets-*.cmake")
      if(_cmake_old_config_files)
        string(REPLACE ";" ", " _cmake_old_config_files_text "${_cmake_old_config_files}")
        message(STATUS "Old export file \"$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/source/cmake/components/ticlang/TiUtilsJsonM4Targets.cmake\" will be replaced.  Removing files [${_cmake_old_config_files_text}].")
        unset(_cmake_old_config_files_text)
        file(REMOVE ${_cmake_old_config_files})
      endif()
      unset(_cmake_old_config_files)
    endif()
    unset(_cmake_export_file_changed)
  endif()
  file(INSTALL DESTINATION "${CMAKE_INSTALL_PREFIX}/source/cmake/components/ticlang" TYPE FILE FILES "/home/melisa/BLE/simplelink-lowpower-f3-sdk/build/ticlang/source/ti/utils/json/CMakeFiles/Export/5fa65ba26223351ed653e81e57558549/TiUtilsJsonM4Targets.cmake")
  if(CMAKE_INSTALL_CONFIG_NAME MATCHES "^([Rr][Ee][Ll][Ee][Aa][Ss][Ee])$")
    file(INSTALL DESTINATION "${CMAKE_INSTALL_PREFIX}/source/cmake/components/ticlang" TYPE FILE FILES "/home/melisa/BLE/simplelink-lowpower-f3-sdk/build/ticlang/source/ti/utils/json/CMakeFiles/Export/5fa65ba26223351ed653e81e57558549/TiUtilsJsonM4Targets-release.cmake")
  endif()
endif()

if(CMAKE_INSTALL_COMPONENT STREQUAL "Unspecified" OR NOT CMAKE_INSTALL_COMPONENT)
  file(INSTALL DESTINATION "${CMAKE_INSTALL_PREFIX}/source/ti/utils/json/lib/ticlang/m4f" TYPE STATIC_LIBRARY FILES "/home/melisa/BLE/simplelink-lowpower-f3-sdk/build/ticlang/source/ti/utils/json/lib/ticlang/m4f/json_release/json_release.a")
endif()

if(CMAKE_INSTALL_COMPONENT STREQUAL "Unspecified" OR NOT CMAKE_INSTALL_COMPONENT)
  include("/home/melisa/BLE/simplelink-lowpower-f3-sdk/build/ticlang/source/ti/utils/json/CMakeFiles/json_m4f.dir/install-cxx-module-bmi-Release.cmake" OPTIONAL)
endif()

if(CMAKE_INSTALL_COMPONENT STREQUAL "Unspecified" OR NOT CMAKE_INSTALL_COMPONENT)
  if(EXISTS "$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/source/cmake/components/ticlang/TiUtilsJsonM4FTargets.cmake")
    file(DIFFERENT _cmake_export_file_changed FILES
         "$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/source/cmake/components/ticlang/TiUtilsJsonM4FTargets.cmake"
         "/home/melisa/BLE/simplelink-lowpower-f3-sdk/build/ticlang/source/ti/utils/json/CMakeFiles/Export/5fa65ba26223351ed653e81e57558549/TiUtilsJsonM4FTargets.cmake")
    if(_cmake_export_file_changed)
      file(GLOB _cmake_old_config_files "$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/source/cmake/components/ticlang/TiUtilsJsonM4FTargets-*.cmake")
      if(_cmake_old_config_files)
        string(REPLACE ";" ", " _cmake_old_config_files_text "${_cmake_old_config_files}")
        message(STATUS "Old export file \"$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/source/cmake/components/ticlang/TiUtilsJsonM4FTargets.cmake\" will be replaced.  Removing files [${_cmake_old_config_files_text}].")
        unset(_cmake_old_config_files_text)
        file(REMOVE ${_cmake_old_config_files})
      endif()
      unset(_cmake_old_config_files)
    endif()
    unset(_cmake_export_file_changed)
  endif()
  file(INSTALL DESTINATION "${CMAKE_INSTALL_PREFIX}/source/cmake/components/ticlang" TYPE FILE FILES "/home/melisa/BLE/simplelink-lowpower-f3-sdk/build/ticlang/source/ti/utils/json/CMakeFiles/Export/5fa65ba26223351ed653e81e57558549/TiUtilsJsonM4FTargets.cmake")
  if(CMAKE_INSTALL_CONFIG_NAME MATCHES "^([Rr][Ee][Ll][Ee][Aa][Ss][Ee])$")
    file(INSTALL DESTINATION "${CMAKE_INSTALL_PREFIX}/source/cmake/components/ticlang" TYPE FILE FILES "/home/melisa/BLE/simplelink-lowpower-f3-sdk/build/ticlang/source/ti/utils/json/CMakeFiles/Export/5fa65ba26223351ed653e81e57558549/TiUtilsJsonM4FTargets-release.cmake")
  endif()
endif()

if(CMAKE_INSTALL_COMPONENT STREQUAL "Unspecified" OR NOT CMAKE_INSTALL_COMPONENT)
  file(INSTALL DESTINATION "${CMAKE_INSTALL_PREFIX}/source/ti/utils/json/lib/ticlang/m33f" TYPE STATIC_LIBRARY FILES "/home/melisa/BLE/simplelink-lowpower-f3-sdk/build/ticlang/source/ti/utils/json/lib/ticlang/m33f/json_release/json_release.a")
endif()

if(CMAKE_INSTALL_COMPONENT STREQUAL "Unspecified" OR NOT CMAKE_INSTALL_COMPONENT)
  include("/home/melisa/BLE/simplelink-lowpower-f3-sdk/build/ticlang/source/ti/utils/json/CMakeFiles/json_m33f.dir/install-cxx-module-bmi-Release.cmake" OPTIONAL)
endif()

if(CMAKE_INSTALL_COMPONENT STREQUAL "Unspecified" OR NOT CMAKE_INSTALL_COMPONENT)
  if(EXISTS "$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/source/cmake/components/ticlang/TiUtilsJsonM33FTargets.cmake")
    file(DIFFERENT _cmake_export_file_changed FILES
         "$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/source/cmake/components/ticlang/TiUtilsJsonM33FTargets.cmake"
         "/home/melisa/BLE/simplelink-lowpower-f3-sdk/build/ticlang/source/ti/utils/json/CMakeFiles/Export/5fa65ba26223351ed653e81e57558549/TiUtilsJsonM33FTargets.cmake")
    if(_cmake_export_file_changed)
      file(GLOB _cmake_old_config_files "$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/source/cmake/components/ticlang/TiUtilsJsonM33FTargets-*.cmake")
      if(_cmake_old_config_files)
        string(REPLACE ";" ", " _cmake_old_config_files_text "${_cmake_old_config_files}")
        message(STATUS "Old export file \"$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/source/cmake/components/ticlang/TiUtilsJsonM33FTargets.cmake\" will be replaced.  Removing files [${_cmake_old_config_files_text}].")
        unset(_cmake_old_config_files_text)
        file(REMOVE ${_cmake_old_config_files})
      endif()
      unset(_cmake_old_config_files)
    endif()
    unset(_cmake_export_file_changed)
  endif()
  file(INSTALL DESTINATION "${CMAKE_INSTALL_PREFIX}/source/cmake/components/ticlang" TYPE FILE FILES "/home/melisa/BLE/simplelink-lowpower-f3-sdk/build/ticlang/source/ti/utils/json/CMakeFiles/Export/5fa65ba26223351ed653e81e57558549/TiUtilsJsonM33FTargets.cmake")
  if(CMAKE_INSTALL_CONFIG_NAME MATCHES "^([Rr][Ee][Ll][Ee][Aa][Ss][Ee])$")
    file(INSTALL DESTINATION "${CMAKE_INSTALL_PREFIX}/source/cmake/components/ticlang" TYPE FILE FILES "/home/melisa/BLE/simplelink-lowpower-f3-sdk/build/ticlang/source/ti/utils/json/CMakeFiles/Export/5fa65ba26223351ed653e81e57558549/TiUtilsJsonM33FTargets-release.cmake")
  endif()
endif()

if(CMAKE_INSTALL_COMPONENT STREQUAL "Unspecified" OR NOT CMAKE_INSTALL_COMPONENT)
  list(APPEND CMAKE_ABSOLUTE_DESTINATION_FILES
   "/home/melisa/BLE/simplelink-lowpower-f3-sdk/source/cmake/components/ticlang/TiUtilsJsonConfig.cmake")
  if(CMAKE_WARN_ON_ABSOLUTE_INSTALL_DESTINATION)
    message(WARNING "ABSOLUTE path INSTALL DESTINATION : ${CMAKE_ABSOLUTE_DESTINATION_FILES}")
  endif()
  if(CMAKE_ERROR_ON_ABSOLUTE_INSTALL_DESTINATION)
    message(FATAL_ERROR "ABSOLUTE path INSTALL DESTINATION forbidden (by caller): ${CMAKE_ABSOLUTE_DESTINATION_FILES}")
  endif()
  file(INSTALL DESTINATION "/home/melisa/BLE/simplelink-lowpower-f3-sdk/source/cmake/components/ticlang" TYPE FILE FILES "/home/melisa/BLE/simplelink-lowpower-f3-sdk/build/ticlang/source/ti/utils/json/source/cmake/components/ticlang/TiUtilsJsonConfig.cmake")
endif()

