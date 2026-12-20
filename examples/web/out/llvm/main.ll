target datalayout = "e-m:o-i64:64-i128:128-n32:64-S128"
target triple = "arm64-apple-macosx27.2.0"

%Unit = type i1
%Bool = type i1
%Byte = type i8
%Word8 = type i8
%Word16 = type i16
%Word32 = type i32
%Word64 = type i64
%Word128 = type i128
%Char8 = type i8
%Char16 = type i16
%Char32 = type i32
%Int8 = type i8
%Int16 = type i16
%Int32 = type i32
%Int64 = type i64
%Int128 = type i128
%Nat8 = type i8
%Nat16 = type i16
%Nat32 = type i32
%Nat64 = type i64
%Nat128 = type i128
%Float16 = type half
%Float32 = type float
%Float64 = type double
%Fixed32 = type i32
%Fixed64 = type i64
%Size = type i64
%Str8 = type [0 x %Char8]
%Str16 = type [0 x %Char16]
%Str32 = type [0 x %Char32]
%__VA_List = type ptr

declare void @llvm.memcpy.p0.p0.i32(ptr, ptr, i32, i1)
declare void @llvm.memmove.p0.p0.i32(ptr, ptr, i32, i1)
declare void @llvm.memset.p0.i32(ptr, i8, i32, i1)
declare ptr @llvm.stacksave()
declare void @llvm.stackrestore(ptr)

; MODULE: main

; -- print includes --
; from included ctypes64
%Str = type %Str8
%Char = type %Char8
%ConstChar = type %Char
%SignedChar = type %Int8
%UnsignedChar = type %Nat8
%Short = type %Int16
%UnsignedShort = type %Nat16
%Int = type %Int32
%UnsignedInt = type %Nat32
%LongInt = type %Int64
%UnsignedLongInt = type %Nat64
%Long = type %Int64
%UnsignedLong = type %Nat64
%LongLong = type %Int64
%UnsignedLongLong = type %Nat64
%LongLongInt = type %Int64
%UnsignedLongLongInt = type %Nat64
%Float = type %Float32
%Double = type %Float64
%LongDouble = type %Float64
%SizeT = type %UnsignedLongInt
%SSizeT = type %LongInt
%IntPtrT = type %Nat64
%PtrDiffT = type %Int64
%OffT = type %Int64
%USecondsT = type %Nat32
%PIDT = type %Int32
%UIDT = type %Nat32
%GIDT = type %Nat32
; from included ctypes
; from included stdio
%FILE = type opaque
%FposT = type %Nat8
%CharStr = type %Str
%ConstCharStr = type %CharStr
declare %Int @fclose(ptr %f)
declare %Int @feof(ptr %f)
declare %Int @ferror(ptr %f)
declare %Int @fflush(ptr %f)
declare %Int @fgetpos(ptr %f, ptr %pos)
declare ptr @fopen(ptr %fname, ptr %mode)
declare %SizeT @fread(ptr %buf, %SizeT %size, %SizeT %count, ptr %f)
declare %SizeT @fwrite(ptr %buf, %SizeT %size, %SizeT %count, ptr %f)
declare ptr @freopen(ptr %fname, ptr %mode, ptr %f)
declare %Int @fseek(ptr %f, %LongInt %offset, %Int %whence)
declare %Int @fsetpos(ptr %f, ptr %pos)
declare %LongInt @ftell(ptr %f)
declare %Int @remove(ptr %fname)
declare %Int @rename(ptr %old_filename, ptr %new_filename)
declare void @rewind(ptr %f)
declare void @setbuf(ptr %f, ptr %buf)
declare %Int @setvbuf(ptr %f, ptr %buf, %Int %mode, %SizeT %size)
declare ptr @tmpfile()
declare ptr @tmpnam(ptr %str)
declare %Int @printf(ptr %str, ...)
declare %Int @scanf(ptr %str, ...)
declare %Int @fprintf(ptr %f, ptr %format, ...)
declare %Int @fscanf(ptr %f, ptr %format, ...)
declare %Int @sscanf(ptr %buf, ptr %format, ...)
declare %Int @sprintf(ptr %buf, ptr %format, ...)
declare %Int @snprintf(ptr %buf, %SizeT %size, ptr %format, ...)
declare %Int @vfprintf(ptr %f, ptr %format, %__VA_List %args)
declare %Int @vprintf(ptr %format, %__VA_List %args)
declare %Int @vsprintf(ptr %str, ptr %format, %__VA_List %args)
declare %Int @vsnprintf(ptr %str, %SizeT %n, ptr %format, %__VA_List %args)
declare %Int @__vsnprintf_chk(ptr %dest, %SizeT %len, %Int %flags, %SizeT %dstlen, ptr %format, %__VA_List %arg)
declare %Int @fgetc(ptr %f)
declare %Int @fputc(%Int %char, ptr %f)
declare ptr @fgets(ptr %str, %Int %n, ptr %f)
declare %Int @fputs(ptr %str, ptr %f)
declare %Int @getc(ptr %f)
declare %Int @getchar()
declare %Int @putc(%Int %char, ptr %f)
declare %Int @putchar(%Int %char)
declare %Int @puts(ptr %str)
declare %Int @ungetc(%Int %char, ptr %f)
declare void @perror(ptr %str)
; from included stdlib
declare void @abort()
declare %Int @abs(%Int %x)
declare %Int @atexit(ptr %x)
declare %Double @atof(ptr %nptr)
declare %Int @atoi(ptr %nptr)
declare %LongInt @atol(ptr %nptr)
declare ptr @calloc(%SizeT %num, %SizeT %size)
declare void @exit(%Int %x)
declare void @free(ptr %ptr)
declare ptr @getenv(ptr %name)
declare %LongInt @labs(%LongInt %x)
declare ptr @secure_getenv(ptr %name)
declare ptr @malloc(%SizeT %size)
declare %Int @system(ptr %string)
; from included string
declare ptr @memset(ptr %mem, %Int %c, %SizeT %n)
declare ptr @memcpy(ptr %dst, ptr %src, %SizeT %len)
declare ptr @memmove(ptr %dst, ptr %src, %SizeT %n)
declare %Int @memcmp(ptr %p0, ptr %p1, %SizeT %num)
declare %SizeT @strlen(ptr %s)
declare %Int @strcmp(ptr %s1, ptr %s2)
declare %Int @strncmp(ptr %s1, ptr %s2, %SizeT %n)
declare ptr @strcpy(ptr %dst, ptr %src)
declare ptr @strncpy(ptr %dst, ptr %src, %SizeT %n)
declare ptr @strcat(ptr %s1, ptr %s2)
declare ptr @strncat(ptr %s1, ptr %s2, %SizeT %n)
declare ptr @strerror(%Int %error)
declare %SizeT @strcspn(ptr %str1, ptr %str2)
; from included unistd
declare %Int @access(ptr %path, %Int %amode)
declare %UnsignedInt @alarm(%UnsignedInt %seconds)
declare %Int @brk(ptr %end_data_segment)
declare %Int @chdir(ptr %path)
declare %Int @chroot(ptr %path)
declare %Int @chown(ptr %pathname, %UIDT %owner, %GIDT %group)
declare %Int @close(%Int %fildes)
declare %SizeT @confstr(%Int %name, ptr %buf, %SizeT %len)
declare ptr @crypt(ptr %key, ptr %salt)
declare ptr @ctermid(ptr %s)
declare ptr @cuserid(ptr %s)
declare %Int @dup(%Int %fildes)
declare %Int @dup2(%Int %fildes, %Int %fildes2)
declare void @encrypt(ptr %block, %Int %edflag)
declare %Int @execl(ptr %path, ptr %arg0, ...)
declare %Int @execle(ptr %path, ptr %arg0, ...)
declare %Int @execlp(ptr %file, ptr %arg0, ...)
declare %Int @execv(ptr %path, ptr %argv)
declare %Int @execve(ptr %path, ptr %argv, ptr %envp)
declare %Int @execvp(ptr %file, ptr %argv)
declare void @_exit(%Int %status)
declare %Int @fchown(%Int %fildes, %UIDT %owner, %GIDT %group)
declare %Int @fchdir(%Int %fildes)
declare %Int @fdatasync(%Int %fildes)
declare %PIDT @fork()
declare %LongInt @fpathconf(%Int %fildes, %Int %name)
declare %Int @fsync(%Int %fildes)
declare %Int @ftruncate(%Int %fildes, %OffT %length)
declare ptr @getcwd(ptr %buf, %SizeT %size)
declare %Int @getdtablesize()
declare %GIDT @getegid()
declare %UIDT @geteuid()
declare %GIDT @getgid()
declare %Int @getgroups(%Int %gidsetsize, ptr %grouplist)
declare %Long @gethostid()
declare ptr @getlogin()
declare %Int @getlogin_r(ptr %name, %SizeT %namesize)
declare %Int @getopt(%Int %argc, ptr %argv, ptr %optstring)
declare %Int @getpagesize()
declare ptr @getpass(ptr %prompt)
declare %PIDT @getpgid(%PIDT %pid)
declare %PIDT @getpgrp()
declare %PIDT @getpid()
declare %PIDT @getppid()
declare %PIDT @getsid(%PIDT %pid)
declare %UIDT @getuid()
declare ptr @getwd(ptr %path_name)
declare %Int @isatty(%Int %fildes)
declare %Int @lchown(ptr %path, %UIDT %owner, %GIDT %group)
declare %Int @link(ptr %path1, ptr %path2)
declare %Int @lockf(%Int %fildes, %Int %function, %OffT %size)
declare %OffT @lseek(%Int %fildes, %OffT %offset, %Int %whence)
declare %Int @nice(%Int %incr)
declare %LongInt @pathconf(ptr %path, %Int %name)
declare %Int @pause()
declare %Int @pipe(ptr %fildes)
declare %SSizeT @pread(%Int %fildes, ptr %buf, %SizeT %nbyte, %OffT %offset)
declare %SSizeT @pwrite(%Int %fildes, ptr %buf, %SizeT %nbyte, %OffT %offset)
declare %SSizeT @read(%Int %fildes, ptr %buf, %SizeT %nbyte)
declare %Int @readlink(ptr %path, ptr %buf, %SizeT %bufsize)
declare %Int @rmdir(ptr %path)
declare ptr @sbrk(%IntPtrT %incr)
declare %Int @setgid(%GIDT %gid)
declare %Int @setpgid(%PIDT %pid, %PIDT %pgid)
declare %PIDT @setpgrp()
declare %Int @setregid(%GIDT %rgid, %GIDT %egid)
declare %Int @setreuid(%UIDT %ruid, %UIDT %euid)
declare %PIDT @setsid()
declare %Int @setuid(%UIDT %uid)
declare %UnsignedInt @sleep(%UnsignedInt %seconds)
declare void @swab(ptr %src, ptr %dst, %SSizeT %nbytes)
declare %Int @symlink(ptr %path1, ptr %path2)
declare void @sync()
declare %LongInt @sysconf(%Int %name)
declare %PIDT @tcgetpgrp(%Int %fildes)
declare %Int @tcsetpgrp(%Int %fildes, %PIDT %pgid_id)
declare %Int @truncate(ptr %path, %OffT %length)
declare ptr @ttyname(%Int %fildes)
declare %Int @ttyname_r(%Int %fildes, ptr %name, %SizeT %namesize)
declare %USecondsT @ualarm(%USecondsT %useconds, %USecondsT %interval)
declare %Int @unlink(ptr %path)
declare %Int @usleep(%USecondsT %useconds)
declare %PIDT @vfork()
declare %SSizeT @write(%Int %fildes, ptr %buf, %SizeT %nbyte)
; from included socket
%InAddrT = type %Nat32
%InPortT = type %Nat16
%SocklenT = type %Nat32
%SockAddr = type {
	%UnsignedShort,
	[14 x %Char8]
}

%Struct_in_addr = type {
	%InAddrT
}

%SockAddrIn = type {
	%Nat8,
	%Nat8,
	%UnsignedShort,
	%Struct_in_addr,
	[8 x %Nat8]
}

declare %Int @setsockopt(%Int %socket, %Int %level, %Int %option_name, ptr %option_value, %SocklenT %option_len)
%AddressFamily = type %Nat8
declare %InAddrT @inet_addr(ptr %cp)
declare %Int @socket(%AddressFamily zeroext %domain, %Int %_type, %Int %protocol)
declare %Int @bind(%Int %socket, ptr %addr, %SocklenT %addrlen)
declare %Int @listen(%Int %socket, %Int %backlog)
declare %Int @connect(%Int %socket, ptr %addr, %SocklenT %addrlen)
declare %SSizeT @send(%Int %socket, ptr %buf, %SizeT %len, %Int %flags)
declare %SSizeT @recv(%Int %socket, ptr %buf, %SizeT %len, %Int %flags)
declare %Int @accept(%Int %socket, ptr %addr, ptr %addrlen)
; from included inet
declare %Word32 @htonl(%Word32 %host32)
declare %Word32 @ntohl(%Word32 %net32)
declare zeroext %Word16 @ntohs(%Word16 zeroext %net16)
declare zeroext %Word16 @htons(%Word16 zeroext %x)
; -- end print includes --
; -- print imports 'main' --

; from import "builtin"

; end from import "builtin"
; -- end print imports 'main' --
; -- strings --
@.str1 = private constant [19 x i8] [i8 99, i8 97, i8 110, i8 110, i8 111, i8 116, i8 32, i8 114, i8 101, i8 97, i8 100, i8 32, i8 115, i8 111, i8 99, i8 107, i8 101, i8 116, i8 0]
@.str2 = private constant [22 x i8] [i8 82, i8 101, i8 99, i8 101, i8 105, i8 118, i8 101, i8 100, i8 32, i8 114, i8 101, i8 113, i8 117, i8 101, i8 115, i8 116, i8 58, i8 10, i8 37, i8 115, i8 10, i8 0]
@.str3 = private constant [56 x i8] [i8 37, i8 115, i8 60, i8 104, i8 116, i8 109, i8 108, i8 62, i8 60, i8 98, i8 111, i8 100, i8 121, i8 62, i8 60, i8 104, i8 49, i8 62, i8 72, i8 101, i8 108, i8 108, i8 111, i8 44, i8 32, i8 87, i8 111, i8 114, i8 108, i8 100, i8 33, i8 32, i8 40, i8 37, i8 100, i8 41, i8 60, i8 47, i8 104, i8 49, i8 62, i8 60, i8 47, i8 98, i8 111, i8 100, i8 121, i8 62, i8 60, i8 47, i8 104, i8 116, i8 109, i8 108, i8 62, i8 0]
@.str4 = private constant [21 x i8] [i8 99, i8 97, i8 110, i8 110, i8 111, i8 116, i8 32, i8 99, i8 114, i8 101, i8 97, i8 116, i8 101, i8 32, i8 115, i8 111, i8 99, i8 107, i8 101, i8 116, i8 0]
@.str5 = private constant [19 x i8] [i8 99, i8 97, i8 110, i8 110, i8 111, i8 116, i8 32, i8 98, i8 105, i8 110, i8 100, i8 32, i8 115, i8 111, i8 99, i8 107, i8 101, i8 116, i8 0]
@.str6 = private constant [21 x i8] [i8 99, i8 97, i8 110, i8 110, i8 111, i8 116, i8 32, i8 108, i8 105, i8 115, i8 116, i8 101, i8 110, i8 32, i8 115, i8 111, i8 99, i8 107, i8 101, i8 116, i8 0]
@.str7 = private constant [32 x i8] [i8 83, i8 101, i8 114, i8 118, i8 101, i8 114, i8 32, i8 108, i8 105, i8 115, i8 116, i8 101, i8 110, i8 105, i8 110, i8 103, i8 32, i8 111, i8 110, i8 32, i8 112, i8 111, i8 114, i8 116, i8 32, i8 37, i8 100, i8 46, i8 46, i8 46, i8 10, i8 0]
@.str8 = private constant [25 x i8] [i8 99, i8 97, i8 110, i8 110, i8 111, i8 116, i8 32, i8 97, i8 99, i8 99, i8 101, i8 112, i8 116, i8 32, i8 99, i8 111, i8 110, i8 110, i8 101, i8 99, i8 116, i8 105, i8 111, i8 110, i8 0]
; -- endstrings --
@httpHeader = internal constant [64 x i8] [i8 72, i8 84, i8 84, i8 80, i8 47, i8 49, i8 46, i8 49, i8 32, i8 50, i8 48, i8 48, i8 32, i8 79, i8 75, i8 13, i8 10, i8 67, i8 111, i8 110, i8 116, i8 101, i8 110, i8 116, i8 45, i8 84, i8 121, i8 112, i8 101, i8 58, i8 32, i8 116, i8 101, i8 120, i8 116, i8 47, i8 104, i8 116, i8 109, i8 108, i8 13, i8 10, i8 67, i8 111, i8 110, i8 110, i8 101, i8 99, i8 116, i8 105, i8 111, i8 110, i8 58, i8 32, i8 99, i8 108, i8 111, i8 115, i8 101, i8 13, i8 10, i8 13, i8 10, i8 0]
@pageCounter = internal global %Nat32 0


;@extern
;@c_no_print
;func htons (x: Word16) -> Word16 {
;	return (x << 8) | (x >> 8)
;}
define internal void @handleRequest(%Int32 %clientSocket) {
	%buffer = alloca [1024 x %Word8], align 1
	%response = alloca [1024 x %Char8], align 1
	call void (ptr, i8, i32, i1) @llvm.memset.p0.i32(ptr %buffer, i8 0, %Nat32 1024, i1 0)
	%bytesReceived = call %SSizeT @read(%Int32 %clientSocket, ptr %buffer, %SizeT 1023)
; if_0
	%1 = icmp slt %SSizeT %bytesReceived, 0
	br %Bool %1, label %2, label %5
2:
	; then_0
	call void @perror(ptr @.str1)
	%3 = call %Int @close(%Int32 %clientSocket)
	ret void
4:
	br label %5
5:
	; endif_0
	%6 = trunc %SSizeT %bytesReceived to %Nat32
	%7 = getelementptr [1024 x %Word8], ptr %buffer, %Int32 0, %Nat32 %6
	store %Word8 0, ptr %7
	%8 = call %Int (ptr, ...) @printf(ptr @.str2, ptr %buffer)
	call void (ptr, i8, i32, i1) @llvm.memset.p0.i32(ptr %response, i8 0, %Nat32 1024, i1 0)
	%9 = load %Nat32, ptr @pageCounter
	%10 = call %Int (ptr, ptr, ...) @sprintf(ptr %response, ptr @.str3, ptr @httpHeader, %Nat32 %9)
	%11 = call %SizeT @strlen(ptr %response)
	%12 = call %SSizeT @write(%Int32 %clientSocket, ptr %response, %SizeT %11)
	%13 = call %Int @close(%Int32 %clientSocket)
	ret void
}

define %Int32 @main() {
	%serverAddr = alloca %SockAddrIn, align 4
	%rc = alloca %Int, align 4
	%clientAddr = alloca %SockAddrIn, align 4
	%clientAdrLen = alloca %SocklenT, align 4
	%serverSocket = call %Int @socket(%AddressFamily zeroext 2, %Int 1, %Int 0)
; if_0
	%1 = icmp slt %Int %serverSocket, 0
	br %Bool %1, label %2, label %3
2:
	; then_0
	call void @perror(ptr @.str4)
	call void @exit(%Int 1)
	br label %3
3:
	; endif_0
	call void (ptr, i8, i32, i1) @llvm.memset.p0.i32(ptr %serverAddr, i8 0, %Nat32 16, i1 0)
	%4 = getelementptr %SockAddrIn, ptr %serverAddr, %Int32 0, %Int32 1
	store %AddressFamily 2, ptr %4
	%5 = getelementptr %SockAddrIn, ptr %serverAddr, %Int32 0, %Int32 2
	store %UnsignedShort 36895, ptr %5
	%6 = call %Int @bind(%Int %serverSocket, ptr %serverAddr, %SocklenT 16)
	store %Int %6, ptr %rc
; if_1
	%7 = load %Int, ptr %rc
	%8 = icmp slt %Int %7, 0
	br %Bool %8, label %9, label %11
9:
	; then_1
	call void @perror(ptr @.str5)
	%10 = call %Int @close(%Int %serverSocket)
	call void @exit(%Int 1)
	br label %11
11:
	; endif_1
	%12 = call %Int @listen(%Int %serverSocket, %Int 5)
	store %Int %12, ptr %rc
; if_2
	%13 = load %Int, ptr %rc
	%14 = icmp slt %Int %13, 0
	br %Bool %14, label %15, label %17
15:
	; then_2
	call void @perror(ptr @.str6)
	%16 = call %Int @close(%Int %serverSocket)
	call void @exit(%Int 1)
	br label %17
17:
	; endif_2
	%18 = call %Int (ptr, ...) @printf(ptr @.str7, %Nat32 8080)
; while_1
	br label %19
19:
	; again_1
	br %Bool 1, label %20, label %27
20:
	; body_1
	call void (ptr, i8, i32, i1) @llvm.memset.p0.i32(ptr %clientAddr, i8 0, %Nat32 16, i1 0)
	store %SocklenT 16, ptr %clientAdrLen
	%clientSocket = call %Int @accept(%Int %serverSocket, ptr %clientAddr, ptr %clientAdrLen)
; if_3
	%21 = icmp slt %Int %clientSocket, 0
	br %Bool %21, label %22, label %24
22:
	; then_3
	call void @perror(ptr @.str8)
	br label %19
23:
	br label %24
24:
	; endif_3
	call void @handleRequest(%Int %clientSocket)
	%25 = load %Nat32, ptr @pageCounter
	%26 = add %Nat32 %25, 1
	store %Nat32 %26, ptr @pageCounter
	br label %19
27:
	; break_1
	%28 = call %Int @close(%Int %serverSocket)
	ret %Int32 0
}
