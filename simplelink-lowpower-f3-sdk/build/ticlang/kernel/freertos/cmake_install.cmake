# Install script for directory: /home/melisa/BLE/simplelink-lowpower-f3-sdk/kernel/freertos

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
  include("/home/melisa/BLE/simplelink-lowpower-f3-sdk/build/ticlang/kernel/freertos/CMakeFiles/freertos.dir/install-cxx-module-bmi-Release.cmake" OPTIONAL)
endif()

if(CMAKE_INSTALL_COMPONENT STREQUAL "Unspecified" OR NOT CMAKE_INSTALL_COMPONENT)
  if(EXISTS "$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/source/cmake/components/ticlang/FreeRTOSALLTargets.cmake")
    file(DIFFERENT _cmake_export_file_changed FILES
         "$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/source/cmake/components/ticlang/FreeRTOSALLTargets.cmake"
         "/home/melisa/BLE/simplelink-lowpower-f3-sdk/build/ticlang/kernel/freertos/CMakeFiles/Export/5fa65ba26223351ed653e81e57558549/FreeRTOSALLTargets.cmake")
    if(_cmake_export_file_changed)
      file(GLOB _cmake_old_config_files "$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/source/cmake/components/ticlang/FreeRTOSALLTargets-*.cmake")
      if(_cmake_old_config_files)
        string(REPLACE ";" ", " _cmake_old_config_files_text "${_cmake_old_config_files}")
        message(STATUS "Old export file \"$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/source/cmake/components/ticlang/FreeRTOSALLTargets.cmake\" will be replaced.  Removing files [${_cmake_old_config_files_text}].")
        unset(_cmake_old_config_files_text)
        file(REMOVE ${_cmake_old_config_files})
      endif()
      unset(_cmake_old_config_files)
    endif()
    unset(_cmake_export_file_changed)
  endif()
  file(INSTALL DESTINATION "${CMAKE_INSTALL_PREFIX}/source/cmake/components/ticlang" TYPE FILE FILES "/home/melisa/BLE/simplelink-lowpower-f3-sdk/build/ticlang/kernel/freertos/CMakeFiles/Export/5fa65ba26223351ed653e81e57558549/FreeRTOSALLTargets.cmake")
endif()

if(CMAKE_INSTALL_COMPONENT STREQUAL "Unspecified" OR NOT CMAKE_INSTALL_COMPONENT)
  include("/home/melisa/BLE/simplelink-lowpower-f3-sdk/build/ticlang/kernel/freertos/CMakeFiles/freertos_m0p.dir/install-cxx-module-bmi-Release.cmake" OPTIONAL)
endif()

if(CMAKE_INSTALL_COMPONENT STREQUAL "Unspecified" OR NOT CMAKE_INSTALL_COMPONENT)
  if(EXISTS "$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/source/cmake/components/ticlang/FreeRTOSM0PTargets.cmake")
    file(DIFFERENT _cmake_export_file_changed FILES
         "$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/source/cmake/components/ticlang/FreeRTOSM0PTargets.cmake"
         "/home/melisa/BLE/simplelink-lowpower-f3-sdk/build/ticlang/kernel/freertos/CMakeFiles/Export/5fa65ba26223351ed653e81e57558549/FreeRTOSM0PTargets.cmake")
    if(_cmake_export_file_changed)
      file(GLOB _cmake_old_config_files "$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/source/cmake/components/ticlang/FreeRTOSM0PTargets-*.cmake")
      if(_cmake_old_config_files)
        string(REPLACE ";" ", " _cmake_old_config_files_text "${_cmake_old_config_files}")
        message(STATUS "Old export file \"$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/source/cmake/components/ticlang/FreeRTOSM0PTargets.cmake\" will be replaced.  Removing files [${_cmake_old_config_files_text}].")
        unset(_cmake_old_config_files_text)
        file(REMOVE ${_cmake_old_config_files})
      endif()
      unset(_cmake_old_config_files)
    endif()
    unset(_cmake_export_file_changed)
  endif()
  file(INSTALL DESTINATION "${CMAKE_INSTALL_PREFIX}/source/cmake/components/ticlang" TYPE FILE FILES "/home/melisa/BLE/simplelink-lowpower-f3-sdk/build/ticlang/kernel/freertos/CMakeFiles/Export/5fa65ba26223351ed653e81e57558549/FreeRTOSM0PTargets.cmake")
endif()

if(CMAKE_INSTALL_COMPONENT STREQUAL "Unspecified" OR NOT CMAKE_INSTALL_COMPONENT)
  include("/home/melisa/BLE/simplelink-lowpower-f3-sdk/build/ticlang/kernel/freertos/CMakeFiles/freertos_m4.dir/install-cxx-module-bmi-Release.cmake" OPTIONAL)
endif()

if(CMAKE_INSTALL_COMPONENT STREQUAL "Unspecified" OR NOT CMAKE_INSTALL_COMPONENT)
  if(EXISTS "$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/source/cmake/components/ticlang/FreeRTOSM4Targets.cmake")
    file(DIFFERENT _cmake_export_file_changed FILES
         "$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/source/cmake/components/ticlang/FreeRTOSM4Targets.cmake"
         "/home/melisa/BLE/simplelink-lowpower-f3-sdk/build/ticlang/kernel/freertos/CMakeFiles/Export/5fa65ba26223351ed653e81e57558549/FreeRTOSM4Targets.cmake")
    if(_cmake_export_file_changed)
      file(GLOB _cmake_old_config_files "$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/source/cmake/components/ticlang/FreeRTOSM4Targets-*.cmake")
      if(_cmake_old_config_files)
        string(REPLACE ";" ", " _cmake_old_config_files_text "${_cmake_old_config_files}")
        message(STATUS "Old export file \"$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/source/cmake/components/ticlang/FreeRTOSM4Targets.cmake\" will be replaced.  Removing files [${_cmake_old_config_files_text}].")
        unset(_cmake_old_config_files_text)
        file(REMOVE ${_cmake_old_config_files})
      endif()
      unset(_cmake_old_config_files)
    endif()
    unset(_cmake_export_file_changed)
  endif()
  file(INSTALL DESTINATION "${CMAKE_INSTALL_PREFIX}/source/cmake/components/ticlang" TYPE FILE FILES "/home/melisa/BLE/simplelink-lowpower-f3-sdk/build/ticlang/kernel/freertos/CMakeFiles/Export/5fa65ba26223351ed653e81e57558549/FreeRTOSM4Targets.cmake")
endif()

if(CMAKE_INSTALL_COMPONENT STREQUAL "Unspecified" OR NOT CMAKE_INSTALL_COMPONENT)
  include("/home/melisa/BLE/simplelink-lowpower-f3-sdk/build/ticlang/kernel/freertos/CMakeFiles/freertos_m4f.dir/install-cxx-module-bmi-Release.cmake" OPTIONAL)
endif()

if(CMAKE_INSTALL_COMPONENT STREQUAL "Unspecified" OR NOT CMAKE_INSTALL_COMPONENT)
  if(EXISTS "$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/source/cmake/components/ticlang/FreeRTOSM4FTargets.cmake")
    file(DIFFERENT _cmake_export_file_changed FILES
         "$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/source/cmake/components/ticlang/FreeRTOSM4FTargets.cmake"
         "/home/melisa/BLE/simplelink-lowpower-f3-sdk/build/ticlang/kernel/freertos/CMakeFiles/Export/5fa65ba26223351ed653e81e57558549/FreeRTOSM4FTargets.cmake")
    if(_cmake_export_file_changed)
      file(GLOB _cmake_old_config_files "$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/source/cmake/components/ticlang/FreeRTOSM4FTargets-*.cmake")
      if(_cmake_old_config_files)
        string(REPLACE ";" ", " _cmake_old_config_files_text "${_cmake_old_config_files}")
        message(STATUS "Old export file \"$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/source/cmake/components/ticlang/FreeRTOSM4FTargets.cmake\" will be replaced.  Removing files [${_cmake_old_config_files_text}].")
        unset(_cmake_old_config_files_text)
        file(REMOVE ${_cmake_old_config_files})
      endif()
      unset(_cmake_old_config_files)
    endif()
    unset(_cmake_export_file_changed)
  endif()
  file(INSTALL DESTINATION "${CMAKE_INSTALL_PREFIX}/source/cmake/components/ticlang" TYPE FILE FILES "/home/melisa/BLE/simplelink-lowpower-f3-sdk/build/ticlang/kernel/freertos/CMakeFiles/Export/5fa65ba26223351ed653e81e57558549/FreeRTOSM4FTargets.cmake")
endif()

if(CMAKE_INSTALL_COMPONENT STREQUAL "Unspecified" OR NOT CMAKE_INSTALL_COMPONENT)
  include("/home/melisa/BLE/simplelink-lowpower-f3-sdk/build/ticlang/kernel/freertos/CMakeFiles/freertos_m33f.dir/install-cxx-module-bmi-Release.cmake" OPTIONAL)
endif()

if(CMAKE_INSTALL_COMPONENT STREQUAL "Unspecified" OR NOT CMAKE_INSTALL_COMPONENT)
  if(EXISTS "$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/source/cmake/components/ticlang/FreeRTOSM33FTargets.cmake")
    file(DIFFERENT _cmake_export_file_changed FILES
         "$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/source/cmake/components/ticlang/FreeRTOSM33FTargets.cmake"
         "/home/melisa/BLE/simplelink-lowpower-f3-sdk/build/ticlang/kernel/freertos/CMakeFiles/Export/5fa65ba26223351ed653e81e57558549/FreeRTOSM33FTargets.cmake")
    if(_cmake_export_file_changed)
      file(GLOB _cmake_old_config_files "$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/source/cmake/components/ticlang/FreeRTOSM33FTargets-*.cmake")
      if(_cmake_old_config_files)
        string(REPLACE ";" ", " _cmake_old_config_files_text "${_cmake_old_config_files}")
        message(STATUS "Old export file \"$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/source/cmake/components/ticlang/FreeRTOSM33FTargets.cmake\" will be replaced.  Removing files [${_cmake_old_config_files_text}].")
        unset(_cmake_old_config_files_text)
        file(REMOVE ${_cmake_old_config_files})
      endif()
      unset(_cmake_old_config_files)
    endif()
    unset(_cmake_export_file_changed)
  endif()
  file(INSTALL DESTINATION "${CMAKE_INSTALL_PREFIX}/source/cmake/components/ticlang" TYPE FILE FILES "/home/melisa/BLE/simplelink-lowpower-f3-sdk/build/ticlang/kernel/freertos/CMakeFiles/Export/5fa65ba26223351ed653e81e57558549/FreeRTOSM33FTargets.cmake")
endif()

if(CMAKE_INSTALL_COMPONENT STREQUAL "Unspecified" OR NOT CMAKE_INSTALL_COMPONENT)
  include("/home/melisa/BLE/simplelink-lowpower-f3-sdk/build/ticlang/kernel/freertos/CMakeFiles/freertos_m33f_tfm.dir/install-cxx-module-bmi-Release.cmake" OPTIONAL)
endif()

if(CMAKE_INSTALL_COMPONENT STREQUAL "Unspecified" OR NOT CMAKE_INSTALL_COMPONENT)
  list(APPEND CMAKE_ABSOLUTE_DESTINATION_FILES
   "/home/melisa/BLE/simplelink-lowpower-f3-sdk/source/cmake/components/ticlang/FreeRTOSConfig.cmake")
  if(CMAKE_WARN_ON_ABSOLUTE_INSTALL_DESTINATION)
    message(WARNING "ABSOLUTE path INSTALL DESTINATION : ${CMAKE_ABSOLUTE_DESTINATION_FILES}")
  endif()
  if(CMAKE_ERROR_ON_ABSOLUTE_INSTALL_DESTINATION)
    message(FATAL_ERROR "ABSOLUTE path INSTALL DESTINATION forbidden (by caller): ${CMAKE_ABSOLUTE_DESTINATION_FILES}")
  endif()
  file(INSTALL DESTINATION "/home/melisa/BLE/simplelink-lowpower-f3-sdk/source/cmake/components/ticlang" TYPE FILE FILES "/home/melisa/BLE/simplelink-lowpower-f3-sdk/build/ticlang/kernel/freertos/source/cmake/components/ticlang/FreeRTOSConfig.cmake")
endif()

