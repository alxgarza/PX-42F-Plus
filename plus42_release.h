#ifndef PLUS42_RELEASE_H
#define PLUS42_RELEASE_H

/* The Plus42 release src/core/ is (tools/update_plus42.sh sets it): the Info
 * screen shows it, and shell_platform() starts with it, which is what
 * Plus42's IDENT turns into its number (1.5.4 -> -1050400; Thomas found it
 * saying -10000, from the "0.1" the port began with). Not PLUS42_VERSION:
 * the core's is its state files' version. */
#define PX_PLUS42_RELEASE "1.5.4"

#endif
