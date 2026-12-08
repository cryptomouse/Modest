target datalayout = "e-m:o-i64:64-i128:128-n32:64-S128"
target triple = "arm64-apple-macosx27.0.0"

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

%CPU.Word = type i64
define weak i1 @memeq(ptr %mem0, ptr %mem1, i64 %len) {
	%1 = udiv i64 %len, 8
	%2 = bitcast ptr %mem0 to ptr
	%3 = bitcast ptr %mem1 to ptr
	%4 = alloca i64
	store i64 0, ptr %4
	br label %again_1
again_1:
	%5 = load i64, ptr %4
	%6 = icmp ult i64 %5, %1
	br i1 %6, label %body_1, label %break_1
body_1:
	%7 = load i64, ptr %4
	%8 = getelementptr inbounds [0 x %CPU.Word], ptr %2, i32 0, i64 %7
	%9 = load %CPU.Word, ptr %8
	%10 = load i64, ptr %4
	%11 = getelementptr inbounds [0 x %CPU.Word], ptr %3, i32 0, i64 %10
	%12 = load %CPU.Word, ptr %11
	%13 = icmp ne %CPU.Word %9, %12
	br i1 %13, label %then_0, label %endif_0
then_0:
	ret i1 0
	br label %endif_0
endif_0:
	%15 = load i64, ptr %4
	%16 = add i64 %15, 1
	store i64 %16, ptr %4
	br label %again_1
break_1:
	%17 = urem i64 %len, 8
	%18 = load i64, ptr %4
	%19 = getelementptr inbounds [0 x %CPU.Word], ptr %2, i32 0, i64 %18
	%20 = bitcast ptr %19 to ptr
	%21 = load i64, ptr %4
	%22 = getelementptr inbounds [0 x %CPU.Word], ptr %3, i32 0, i64 %21
	%23 = bitcast ptr %22 to ptr
	store i64 0, ptr %4
	br label %again_2
again_2:
	%24 = load i64, ptr %4
	%25 = icmp ult i64 %24, %17
	br i1 %25, label %body_2, label %break_2
body_2:
	%26 = load i64, ptr %4
	%27 = getelementptr inbounds [0 x i8], ptr %20, i32 0, i64 %26
	%28 = load i8, ptr %27
	%29 = load i64, ptr %4
	%30 = getelementptr inbounds [0 x i8], ptr %23, i32 0, i64 %29
	%31 = load i8, ptr %30
	%32 = icmp ne i8 %28, %31
	br i1 %32, label %then_1, label %endif_1
then_1:
	ret i1 0
	br label %endif_1
endif_1:
	%34 = load i64, ptr %4
	%35 = add i64 %34, 1
	store i64 %35, ptr %4
	br label %again_2
break_2:
	ret i1 1
}


; MODULE: fsm

; -- print includes --
; from included assert
declare void @assert(%Bool %cond)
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
; -- print imports 'fsm' --

; from import "builtin"

; end from import "builtin"
; -- end print imports 'fsm' --
; -- strings --
@.str1 = private constant [52 x i8] [i8 91, i8 37, i8 115, i8 93, i8 32, i8 102, i8 115, i8 109, i8 32, i8 116, i8 105, i8 109, i8 101, i8 111, i8 117, i8 116, i8 32, i8 40, i8 37, i8 117, i8 41, i8 32, i8 111, i8 99, i8 99, i8 117, i8 114, i8 101, i8 100, i8 44, i8 32, i8 115, i8 119, i8 105, i8 116, i8 99, i8 104, i8 95, i8 116, i8 111, i8 95, i8 115, i8 116, i8 97, i8 103, i8 101, i8 40, i8 37, i8 100, i8 41, i8 10, i8 0]
@.str2 = private constant [23 x i8] [i8 91, i8 37, i8 115, i8 93, i8 32, i8 35, i8 37, i8 115, i8 95, i8 37, i8 117, i8 32, i8 45, i8 62, i8 32, i8 35, i8 37, i8 115, i8 95, i8 37, i8 117, i8 10, i8 0]
@.str3 = private constant [7 x i8] [i8 60, i8 110, i8 117, i8 108, i8 108, i8 62, i8 0]
; -- endstrings --
%fsm_StageId = type %Word16
%fsm_ComplexState = type {
	ptr,
	%fsm_StageId
}

%fsm_StateServiceRoutine = type %fsm_ComplexState (%fsm_ComplexState, ptr)
%fsm_StateDesc = type {
	ptr,
	%Nat16,
	ptr
}

%fsm_FSM = type {
	ptr,
	%fsm_ComplexState,
	%fsm_ComplexState,
	ptr,
	%Nat32,
	%Bool
}

define void @fsm_init(ptr %self, ptr %id, ptr %initState, ptr %payload) {
	%1 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 0
	store ptr %id, ptr %1
	%2 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 1
	call void (ptr, i8, i32, i1) @llvm.memset.p0.i32(ptr %2, i8 0, %Nat32 16, i1 0)
	%3 = getelementptr %fsm_ComplexState, ptr %2, %Int32 0, %Int32 0
	store ptr %initState, ptr %3
	%4 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 2
	call void (ptr, i8, i32, i1) @llvm.memset.p0.i32(ptr %4, i8 0, %Nat32 16, i1 0)
	%5 = getelementptr %fsm_ComplexState, ptr %4, %Int32 0, %Int32 0
	store ptr %initState, ptr %5
	%6 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 3
	store ptr %payload, ptr %6
	%7 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 4
	store %Nat32 0, ptr %7
	%8 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 5
	store %Bool 0, ptr %8
	ret void
}

define void @fsm_task(ptr %self) {
	%state = alloca %fsm_ComplexState
	%next_state = alloca %fsm_ComplexState
; if_0
	%1 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 5
	%2 = load %Bool, ptr %1
	br %Bool %2, label %then_0, label %endif_0
then_0:
	%3 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 5
	store %Bool 0, ptr %3
	%4 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 2
	%5 = call %fsm_ComplexState @fsm_cmdNextStage(ptr %self)
	store %fsm_ComplexState %5, ptr %4
	%6 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 0
	%7 = load ptr, ptr %6
	%8 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 2, %Int32 1
	%9 = load %fsm_StageId, ptr %8
	%10 = zext %fsm_StageId %9 to %Int32
	%11 = call %Int (ptr, ...) @printf(ptr @.str1, ptr %7, %Nat32 0, %Int32 %10)
	br label %endif_0
endif_0:
; if_1
	%12 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 2
	%13 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 1
	%14 = call i1 @__eq.rec.0(ptr %12, ptr %13)
	%15 = icmp eq %Bool %14, 0
	br %Bool %15, label %then_1, label %endif_1
then_1:
	%16 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 1
	call void (ptr, ptr, i32, i1) @llvm.memcpy.p0.p0.i32(ptr %state, ptr %16, %Nat32 16, i1 0)
	%17 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 2
	call void (ptr, ptr, i32, i1) @llvm.memcpy.p0.p0.i32(ptr %next_state, ptr %17, %Nat32 16, i1 0)
	%18 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 0
	%19 = load ptr, ptr %18
	%20 = getelementptr %fsm_ComplexState, ptr %state, %Int32 0, %Int32 0
	%21 = load ptr, ptr %20
	%22 = getelementptr %fsm_StateDesc, ptr %21, %Int32 0, %Int32 0
	%23 = load ptr, ptr %22
	%24 = getelementptr %fsm_ComplexState, ptr %state, %Int32 0, %Int32 1
	%25 = load %fsm_StageId, ptr %24
	%26 = zext %fsm_StageId %25 to %Int32
	%27 = getelementptr %fsm_ComplexState, ptr %next_state, %Int32 0, %Int32 0
	%28 = load ptr, ptr %27
	%29 = getelementptr %fsm_StateDesc, ptr %28, %Int32 0, %Int32 0
	%30 = load ptr, ptr %29
	%31 = getelementptr %fsm_ComplexState, ptr %next_state, %Int32 0, %Int32 1
	%32 = load %fsm_StageId, ptr %31
	%33 = zext %fsm_StageId %32 to %Int32
	%34 = call %Int (ptr, ...) @printf(ptr @.str2, ptr %19, ptr %23, %Int32 %26, ptr %30, %Int32 %33)
	%35 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 1
	%36 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 2
	call void (ptr, ptr, i32, i1) @llvm.memmove.p0.p0.i32(ptr %35, ptr %36, %Nat32 16, i1 0)
	br label %endif_1
endif_1:
	%37 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 1, %Int32 0
	%38 = load ptr, ptr %37
	%39 = getelementptr %fsm_StateDesc, ptr %38, %Int32 0, %Int32 2
	%40 = load ptr, ptr %39
	%41 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 2
	%42 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 1
	%43 = load %fsm_ComplexState, ptr %42
	%44 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 3
	%45 = load ptr, ptr %44
	%46 = call %fsm_ComplexState %40(%fsm_ComplexState %43, ptr %45)
	store %fsm_ComplexState %46, ptr %41
	ret void
}

define void @fsm_tick(ptr %self) {
; if_0
	%1 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 4
	%2 = load %Nat32, ptr %1
	%3 = icmp ugt %Nat32 %2, 0
	br %Bool %3, label %then_0, label %endif_0
then_0:
	%4 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 4
	%5 = load %Nat32, ptr %4
	%6 = sub %Nat32 %5, 1
	store %Nat32 %6, ptr %4
; if_1
	%7 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 4
	%8 = load %Nat32, ptr %7
	%9 = icmp eq %Nat32 %8, 0
	br %Bool %9, label %then_1, label %endif_1
then_1:
	%10 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 5
	store %Bool 1, ptr %10
	br label %endif_1
endif_1:
	br label %endif_0
endif_0:
	ret void
}

define %fsm_ComplexState @fsm_cmdSwitchState(ptr %self, ptr %state) {
	%1 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 4
	store %Nat32 0, ptr %1
	%2 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 5
	store %Bool 0, ptr %2
	%3 = insertvalue %fsm_ComplexState zeroinitializer, ptr %state, 0
	ret %fsm_ComplexState %3
}

define %fsm_ComplexState @fsm_cmdSwitchStage(ptr %self, %Word16 %stage) {
	%newState = alloca %fsm_ComplexState, align 8
	%1 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 4
	store %Nat32 0, ptr %1
	%2 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 5
	store %Bool 0, ptr %2
	%3 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 1
	call void (ptr, ptr, i32, i1) @llvm.memcpy.p0.p0.i32(ptr %newState, ptr %3, %Nat32 16, i1 0)
	%4 = getelementptr %fsm_ComplexState, ptr %newState, %Int32 0, %Int32 1
	%5 = bitcast %Word16 %stage to %fsm_StageId
	store %fsm_StageId %5, ptr %4
	%6 = load %fsm_ComplexState, ptr %newState
	ret %fsm_ComplexState %6
}

define %fsm_ComplexState @fsm_cmdNextStage(ptr %self) {
	%state = alloca %fsm_ComplexState
	%newState = alloca %fsm_ComplexState, align 8
	%1 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 4
	store %Nat32 0, ptr %1
	%2 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 5
	store %Bool 0, ptr %2
	%3 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 1
	call void (ptr, ptr, i32, i1) @llvm.memcpy.p0.p0.i32(ptr %state, ptr %3, %Nat32 16, i1 0)
	%4 = getelementptr %fsm_ComplexState, ptr %state, %Int32 0, %Int32 1
	%5 = load %fsm_StageId, ptr %4
	%6 = bitcast %fsm_StageId %5 to %Nat16
	%7 = add %Nat16 %6, 1
	call void (ptr, ptr, i32, i1) @llvm.memcpy.p0.p0.i32(ptr %newState, ptr %state, %Nat32 16, i1 0)
	%8 = getelementptr %fsm_ComplexState, ptr %newState, %Int32 0, %Int32 1
	%9 = bitcast %Nat16 %7 to %fsm_StageId
	store %fsm_StageId %9, ptr %8
	%10 = load %fsm_ComplexState, ptr %newState
	ret %fsm_ComplexState %10
}

define %fsm_ComplexState @fsm_cmdNextStageLimited(ptr %self, %Nat32 %t) {
	%state = alloca %fsm_ComplexState
	%newState = alloca %fsm_ComplexState, align 8
	%1 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 4
	store %Nat32 %t, ptr %1
	%2 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 1
	call void (ptr, ptr, i32, i1) @llvm.memcpy.p0.p0.i32(ptr %state, ptr %2, %Nat32 16, i1 0)
	%3 = getelementptr %fsm_ComplexState, ptr %state, %Int32 0, %Int32 1
	%4 = load %fsm_StageId, ptr %3
	%5 = bitcast %fsm_StageId %4 to %Nat16
	%6 = add %Nat16 %5, 1
	call void (ptr, ptr, i32, i1) @llvm.memcpy.p0.p0.i32(ptr %newState, ptr %state, %Nat32 16, i1 0)
	%7 = getelementptr %fsm_ComplexState, ptr %newState, %Int32 0, %Int32 1
	%8 = bitcast %Nat16 %6 to %fsm_StageId
	store %fsm_StageId %8, ptr %7
	%9 = load %fsm_ComplexState, ptr %newState
	ret %fsm_ComplexState %9
}

define %fsm_ComplexState @fsm_getComplexState(ptr %__fsm) {
	%fsm = alloca %fsm_FSM
	call void (ptr, ptr, i32, i1) @llvm.memcpy.p0.p0.i32(ptr %fsm, ptr %__fsm, %Nat32 56, i1 0)
	%1 = getelementptr %fsm_FSM, ptr %fsm, %Int32 0, %Int32 1
	%2 = load %fsm_ComplexState, ptr %1
	ret %fsm_ComplexState %2
}

define ptr @fsm_getState(ptr %__fsm) {
	%fsm = alloca %fsm_FSM
	call void (ptr, ptr, i32, i1) @llvm.memcpy.p0.p0.i32(ptr %fsm, ptr %__fsm, %Nat32 56, i1 0)
	%1 = getelementptr %fsm_FSM, ptr %fsm, %Int32 0, %Int32 1, %Int32 0
	%2 = load ptr, ptr %1
	ret ptr %2
}

define %fsm_StageId @fsm_getStage(ptr %__fsm) {
	%fsm = alloca %fsm_FSM
	call void (ptr, ptr, i32, i1) @llvm.memcpy.p0.p0.i32(ptr %fsm, ptr %__fsm, %Nat32 56, i1 0)
	%1 = getelementptr %fsm_FSM, ptr %fsm, %Int32 0, %Int32 1, %Int32 1
	%2 = load %fsm_StageId, ptr %1
	ret %fsm_StageId %2
}

define ptr @fsm_getStateName(ptr %fsm) {
; if_0
	%1 = getelementptr %fsm_FSM, ptr %fsm, %Int32 0, %Int32 1, %Int32 0
	%2 = load ptr, ptr %1
	%3 = icmp eq ptr %2, null
	br %Bool %3, label %then_0, label %endif_0
then_0:
	ret ptr @.str3
4:
	br label %endif_0
endif_0:
	%5 = getelementptr %fsm_FSM, ptr %fsm, %Int32 0, %Int32 1, %Int32 0
	%6 = load ptr, ptr %5
	%7 = getelementptr %fsm_StateDesc, ptr %6, %Int32 0, %Int32 0
	%8 = load ptr, ptr %7
	ret ptr %8
}

define internal i1 @__eq.rec.0(ptr %a, ptr %b) {
entry:
	%0 = getelementptr %fsm_ComplexState, ptr %a, i32 0, i32 0
	%1 = getelementptr %fsm_ComplexState, ptr %b, i32 0, i32 0
	%2 = load ptr, ptr %0
	%3 = load ptr, ptr %1
	%4 = icmp eq ptr %2, %3
	br %Bool %4, label %field_0, label %ne
field_0:
	%5 = getelementptr %fsm_ComplexState, ptr %a, i32 0, i32 1
	%6 = getelementptr %fsm_ComplexState, ptr %b, i32 0, i32 1
	%7 = load %fsm_StageId, ptr %5
	%8 = load %fsm_StageId, ptr %6
	%9 = icmp eq %fsm_StageId %7, %8
	br %Bool %9, label %field_1, label %ne
field_1:
	ret i1 1
ne:
	ret i1 0
}
