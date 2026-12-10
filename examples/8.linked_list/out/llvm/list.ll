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

; MODULE: list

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
; -- end print includes --
; -- print imports 'list' --

; from import "builtin"

; end from import "builtin"
; -- end print imports 'list' --
; -- strings --
@.str1 = private constant [14 x i8] [i8 110, i8 111, i8 100, i8 101, i8 95, i8 103, i8 101, i8 116, i8 40, i8 37, i8 100, i8 41, i8 10, i8 0]
@.str2 = private constant [17 x i8] [i8 110, i8 111, i8 100, i8 101, i8 95, i8 105, i8 110, i8 115, i8 101, i8 114, i8 116, i8 40, i8 37, i8 100, i8 41, i8 10, i8 0]
; -- endstrings --
%list_Node = type {
	ptr,
	ptr,
	ptr
}

%list_List = type {
	ptr,
	ptr,
	%Nat32
}

define ptr @list_create() {
	%1 = call ptr @malloc(%SizeT 24)
; if_0
	%2 = icmp eq ptr %1, null
	br %Bool %2, label %3, label %5
3:
	; then_0
	ret ptr null
4:
	br label %5
5:
	; endif_0
	call void (ptr, i8, i32, i1) @llvm.memset.p0.i32(ptr %1, i8 0, %Nat32 24, i1 0)
	ret ptr %1
}

define %Nat32 @list_size_get(ptr %list) {
; if_0
	%1 = icmp eq ptr %list, null
	br %Bool %1, label %2, label %4
2:
	; then_0
	ret %Nat32 0
3:
	br label %4
4:
	; endif_0
	%5 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 2
	%6 = load %Nat32, ptr %5
	ret %Nat32 %6
}

define ptr @list_first_node_get(ptr %list) {
; if_0
	%1 = icmp eq ptr %list, null
	br %Bool %1, label %2, label %4
2:
	; then_0
	ret ptr null
3:
	br label %4
4:
	; endif_0
	%5 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 0
	%6 = load ptr, ptr %5
	ret ptr %6
}

define ptr @list_last_node_get(ptr %list) {
; if_0
	%1 = icmp eq ptr %list, null
	br %Bool %1, label %2, label %4
2:
	; then_0
	ret ptr null
3:
	br label %4
4:
	; endif_0
	%5 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 1
	%6 = load ptr, ptr %5
	ret ptr %6
}

define ptr @list_node_first(ptr %list, ptr %new_node) {
; if_0
	%1 = icmp eq ptr %list, null
	%2 = icmp eq ptr %new_node, null
	%3 = or %Bool %1, %2
	br %Bool %3, label %4, label %6
4:
	; then_0
	ret ptr null
5:
	br label %6
6:
	; endif_0
	%7 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 0
	store ptr %new_node, ptr %7
	%8 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 1
	store ptr %new_node, ptr %8
	%9 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 2
	%10 = load %Nat32, ptr %9
	%11 = add %Nat32 %10, 1
	store %Nat32 %11, ptr %9
	ret ptr %new_node
}

define ptr @list_node_create() {
	%1 = call ptr @malloc(%SizeT 24)
; if_0
	%2 = icmp eq ptr %1, null
	br %Bool %2, label %3, label %5
3:
	; then_0
	ret ptr null
4:
	br label %5
5:
	; endif_0
	call void (ptr, i8, i32, i1) @llvm.memset.p0.i32(ptr %1, i8 0, %Nat32 24, i1 0)
	ret ptr %1
}

define ptr @list_node_next_get(ptr %node) {
; if_0
	%1 = icmp eq ptr %node, null
	br %Bool %1, label %2, label %4
2:
	; then_0
	ret ptr null
3:
	br label %4
4:
	; endif_0
	%5 = getelementptr %list_Node, ptr %node, %Int32 0, %Int32 0
	%6 = load ptr, ptr %5
	ret ptr %6
}

define ptr @list_node_prev_get(ptr %node) {
; if_0
	%1 = icmp eq ptr %node, null
	br %Bool %1, label %2, label %4
2:
	; then_0
	ret ptr null
3:
	br label %4
4:
	; endif_0
	%5 = getelementptr %list_Node, ptr %node, %Int32 0, %Int32 1
	%6 = load ptr, ptr %5
	ret ptr %6
}

define ptr @list_node_data_get(ptr %node) {
; if_0
	%1 = icmp eq ptr %node, null
	br %Bool %1, label %2, label %4
2:
	; then_0
	ret ptr null
3:
	br label %4
4:
	; endif_0
	%5 = getelementptr %list_Node, ptr %node, %Int32 0, %Int32 2
	%6 = load ptr, ptr %5
	ret ptr %6
}

define void @list_node_insert_right(ptr %left, ptr %new_right) {
	;printf("node_insert_right\n")
	%1 = getelementptr %list_Node, ptr %left, %Int32 0, %Int32 0
	%2 = load ptr, ptr %1
	%3 = getelementptr %list_Node, ptr %left, %Int32 0, %Int32 0
	store ptr %new_right, ptr %3
; if_0
	%4 = icmp ne ptr %2, null
	br %Bool %4, label %5, label %7
5:
	; then_0
	%6 = getelementptr %list_Node, ptr %2, %Int32 0, %Int32 1
	store ptr %new_right, ptr %6
	br label %7
7:
	; endif_0
	%8 = getelementptr %list_Node, ptr %new_right, %Int32 0, %Int32 0
	store ptr %2, ptr %8
	%9 = getelementptr %list_Node, ptr %new_right, %Int32 0, %Int32 1
	store ptr %left, ptr %9
	ret void
}

define ptr @list_node_get(ptr %list, %Int32 %pos) {
	%node = alloca ptr, align 8
	%i = alloca %Nat32, align 4
	%i.2 = alloca %Nat32, align 4
; if_0
	%1 = icmp eq ptr %list, null
	%2 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 2
	%3 = load %Nat32, ptr %2
	%4 = icmp eq %Nat32 %3, 0
	%5 = or %Bool %1, %4
	br %Bool %5, label %6, label %8
6:
	; then_0
	ret ptr null
7:
	br label %8
8:
	; endif_0
	%9 = call %Int (ptr, ...) @printf(ptr @.str1, %Int32 %pos)
	store ptr null, ptr %node
; if_1
	%10 = icmp sge %Int32 %pos, 0
	br %Bool %10, label %11, label %34
11:
	; then_1
	%12 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 0
	%13 = load ptr, ptr %12
	store ptr %13, ptr %node
	%14 = icmp slt %Int32 %pos, 0
	%15 = sub %Int32 0, %pos
	%16 = select %Bool %14, %Int32 %15, %Int32 %pos
	%17 = bitcast %Int32 %16 to %Nat32
; if_2
	%18 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 2
	%19 = load %Nat32, ptr %18
	%20 = icmp ugt %Nat32 %17, %19
	br %Bool %20, label %21, label %23
21:
	; then_2
	ret ptr null
22:
	br label %23
23:
	; endif_2
	store %Nat32 0, ptr %i
; while_1
	br label %24
24:
	; again_1
	%25 = load %Nat32, ptr %i
	%26 = icmp ult %Nat32 %25, %17
	br %Bool %26, label %27, label %33
27:
	; body_1
	%28 = load ptr, ptr %node
	%29 = getelementptr %list_Node, ptr %28, %Int32 0, %Int32 0
	%30 = load ptr, ptr %29
	store ptr %30, ptr %node
	%31 = load %Nat32, ptr %i
	%32 = add %Nat32 %31, 1
	store %Nat32 %32, ptr %i
	br label %24
33:
	; break_1
	br label %59
34:
	; else_1
	%35 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 1
	%36 = load ptr, ptr %35
	store ptr %36, ptr %node
	%37 = sub %Int32 0, %pos
	%38 = icmp slt %Int32 %37, 0
	%39 = sub %Int32 0, %37
	%40 = select %Bool %38, %Int32 %39, %Int32 %37
	%41 = bitcast %Int32 %40 to %Nat32
	%42 = sub %Nat32 %41, 1
; if_3
	%43 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 2
	%44 = load %Nat32, ptr %43
	%45 = icmp ugt %Nat32 %42, %44
	br %Bool %45, label %46, label %48
46:
	; then_3
	ret ptr null
47:
	br label %48
48:
	; endif_3
	store %Nat32 0, ptr %i.2
; while_2
	br label %49
49:
	; again_2
	%50 = load %Nat32, ptr %i.2
	%51 = icmp ult %Nat32 %50, %42
	br %Bool %51, label %52, label %58
52:
	; body_2
	%53 = load ptr, ptr %node
	%54 = getelementptr %list_Node, ptr %53, %Int32 0, %Int32 1
	%55 = load ptr, ptr %54
	store ptr %55, ptr %node
	%56 = load %Nat32, ptr %i.2
	%57 = add %Nat32 %56, 1
	store %Nat32 %57, ptr %i.2
	br label %49
58:
	; break_2
	br label %59
59:
	; endif_1
	%60 = load ptr, ptr %node
	ret ptr %60
}

define ptr @list_node_insert(ptr %list, %Int32 %pos, ptr %new_node) {
; if_0
	%1 = icmp eq ptr %list, null
	%2 = icmp eq ptr %new_node, null
	%3 = or %Bool %1, %2
	br %Bool %3, label %4, label %6
4:
	; then_0
	ret ptr null
5:
	br label %6
6:
	; endif_0
	%7 = call %Int (ptr, ...) @printf(ptr @.str2, %Int32 %pos)
	%8 = call ptr @list_node_get(ptr %list, %Int32 %pos)
; if_1
	%9 = icmp eq ptr %8, null
	br %Bool %9, label %10, label %12
10:
	; then_1
	ret ptr null
11:
	br label %12
12:
	; endif_1
	%13 = call ptr @list_node_prev_get(ptr %8)
; if_2
	%14 = icmp eq ptr %13, null
	br %Bool %14, label %15, label %17
15:
	; then_2
	ret ptr null
16:
	br label %17
17:
	; endif_2
	call void @list_node_insert_right(ptr %13, ptr %new_node)
	%18 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 2
	%19 = load %Nat32, ptr %18
	%20 = add %Nat32 %19, 1
	store %Nat32 %20, ptr %18
	ret ptr %new_node
}

define ptr @list_node_append(ptr %list, ptr %new_node) {
; if_0
	%1 = icmp eq ptr %list, null
	%2 = icmp eq ptr %new_node, null
	%3 = or %Bool %1, %2
	br %Bool %3, label %4, label %6
4:
	; then_0
	ret ptr null
5:
	br label %6
6:
	; endif_0
; if_1
	%7 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 1
	%8 = load ptr, ptr %7
	%9 = icmp eq ptr %8, null
	br %Bool %9, label %10, label %12
10:
	; then_1
	%11 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 0
	store ptr %new_node, ptr %11
	br label %15
12:
	; else_1
	%13 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 1
	%14 = load ptr, ptr %13
	call void @list_node_insert_right(ptr %14, ptr %new_node)
	br label %15
15:
	; endif_1
	%16 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 1
	store ptr %new_node, ptr %16
	%17 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 2
	%18 = load %Nat32, ptr %17
	%19 = add %Nat32 %18, 1
	store %Nat32 %19, ptr %17
	ret ptr %new_node
}

define ptr @list_insert(ptr %list, %Int32 %pos, ptr %data) {
	%1 = call ptr @list_node_create()
; if_0
	%2 = icmp eq ptr %1, null
	br %Bool %2, label %3, label %5
3:
	; then_0
	ret ptr null
4:
	br label %5
5:
	; endif_0
	%6 = getelementptr %list_Node, ptr %1, %Int32 0, %Int32 2
	store ptr %data, ptr %6
	%7 = call ptr @list_node_insert(ptr %list, %Int32 %pos, ptr %1)
	ret ptr %7
}

define ptr @list_append(ptr %list, ptr %data) {
; if_0
	%1 = icmp eq ptr %list, null
	br %Bool %1, label %2, label %4
2:
	; then_0
	ret ptr null
3:
	br label %4
4:
	; endif_0
	%5 = call ptr @list_node_create()
; if_1
	%6 = icmp eq ptr %5, null
	br %Bool %6, label %7, label %9
7:
	; then_1
	ret ptr null
8:
	br label %9
9:
	; endif_1
	%10 = getelementptr %list_Node, ptr %5, %Int32 0, %Int32 2
	store ptr %data, ptr %10
	%11 = call ptr @list_node_append(ptr %list, ptr %5)
; if_2
	%12 = icmp eq ptr %11, null
	br %Bool %12, label %13, label %15
13:
	; then_2
	call void @free(ptr %5)
	ret ptr null
14:
	br label %15
15:
	; endif_2
	ret ptr %11
}
